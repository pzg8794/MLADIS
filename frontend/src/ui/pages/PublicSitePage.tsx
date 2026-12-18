import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import {
  ArrowUpRight,
  Bot,
  CalendarDays,
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CreditCard,
  FileText,
  Globe2,
  HeartHandshake,
  Headphones,
  Home,
  Info,
  LogIn,
  MapPin,
  Menu,
  MessageSquareText,
  Pause,
  PencilLine,
  Play,
  ReceiptText,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  Star,
  Utensils,
  Users,
  Waves,
  Clock,
  X,
  XCircle,
  DollarSign,
  Music2,
  Send,
} from 'lucide-react';
import { AccountFactory } from '../../application/AccountFactory';
import { PublicSiteFactory } from '../../application/PublicSiteFactory';
import { AgentReplyPresentation } from '../../domain/agent';
import {
  AccountReservation,
  AccountSnapshot,
  AgentAccessStatus,
  PublicSiteSnapshot,
  PublicStay,
  PublicUserContext,
  ReservationRequestDraft,
  type PublicRatingCategory,
  type ReservationRequestField,
} from '../../domain/models';
import { getConfiguredLogoUrl } from '../helpers/brand';
import { formatStayName } from '../helpers/stayNames';

type Language = 'en' | 'es';
type LegalKind = 'business' | 'privacy' | 'terms' | 'data-deletion';

const SOL_ORIENS_MAP_EMBED_URL = 'https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d3782.782382437169!2d-69.9484538248079!3d18.538733682558327!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x8eaf897e8fbf9ce9%3A0x2e510419521c5941!2sResidential%20Sol%20Oriens%20V!5e0!3m2!1sen!2sus!4v1781349935983!5m2!1sen!2sus';
const SOL_ORIENS_DIRECTIONS_URL = 'https://maps.app.goo.gl/EhA3JTQ685awyX9T9';
const AGENT_MESSAGE_LIMIT = 500;
const AGENT_MESSAGE_PLACEHOLDER = 'Type your message here...';

function mapEmbedWithDistance(distance: number) {
  return SOL_ORIENS_MAP_EMBED_URL.replace('!1d3782.782382437169!', `!1d${distance}!`);
}

type AdminReservation = {
  id: number;
  guestName: string;
  guestEmail: string;
  stayName: string;
  checkIn: string;
  checkOut: string;
  guests: number;
  status: 'pending' | 'confirmed' | 'cancelled';
  phone: string;
  message: string;
  totalDisplay: string;
  createdAt: string;
};

type AdminSnapshot = {
  reservations: AdminReservation[];
  totalRevenue: string;
  pendingCount: number;
  confirmedCount: number;
  cancelledCount: number;
};

type ApiAgentAccess = {
  agent_key?: string;
  agent_name?: string;
  is_authenticated: boolean;
  question_limit: number;
  questions_used: number;
  remaining_questions: number | null;
  can_ask: boolean;
  login_url: string;
};

type ApiAccountUserContext = {
  authenticated?: boolean;
  profile?: {
    name?: string;
    email?: string;
    phone?: string;
    is_staff?: boolean;
    is_superuser?: boolean;
    email_verified?: boolean;
  } | null;
  is_staff?: boolean;
  is_superuser?: boolean;
  agent?: ApiAgentAccess;
};

type CreatedReservationRequest = {
  id: number;
  request_key: string;
  guest_name: string;
  email: string;
  phone: string;
  item_id: number | null;
  stay_name: string;
  check_in: string;
  check_out: string;
  nights: number;
  guests: number;
  coupon_code: string;
  display_subtotal: string;
  display_discount: string;
  display_deposit: string;
  display_reservation_payment: string;
  display_total: string;
  reservation_payment_cents: number;
  deposit_checkout_url: string;
  reservation_payment_checkout_url: string;
  payment_confirmation_url: string;
  property_rules_url: string;
  damage_terms_url: string;
  property_rules_title: string;
  property_rules_version: string;
  property_rules_body?: string;
  damage_terms_title: string;
  damage_terms_version: string;
  damage_terms_body?: string;
  documents_accepted: boolean;
  admin_test: boolean;
};

type DepositCheckoutResponse = {
  ok?: boolean;
  message?: string;
  checkout_url?: string;
  deposit_id?: number;
  provider?: string;
  status?: string;
  errors?: Record<string, string[]>;
};

type AgentRuleIcon = 'agent' | 'area' | 'calendar' | 'document' | 'guest' | 'payment' | 'star' | 'shield';

type AgentRuleCard = {
  title: string;
  description: string;
  icon: AgentRuleIcon;
  tone: 'blue' | 'green' | 'orange' | 'teal' | 'violet';
};

type AgentRuleTab = {
  id: string;
  label: string;
  cards: AgentRuleCard[];
};

function agentAccessFromApi(data?: Partial<ApiAgentAccess>, fallback?: AgentAccessStatus): AgentAccessStatus {
  return new AgentAccessStatus(
    Boolean(data?.is_authenticated ?? fallback?.isAuthenticated ?? false),
    data?.question_limit ?? fallback?.questionLimit ?? 5,
    data?.questions_used ?? fallback?.questionsUsed ?? 0,
    data?.remaining_questions ?? fallback?.remainingQuestions ?? null,
    Boolean(data?.can_ask ?? fallback?.canAsk ?? false),
    data?.login_url ?? fallback?.loginUrl ?? '/accounts/login/?next=/accounts/',
    data?.agent_key ?? fallback?.agentKey ?? 'public-booking-agent',
    data?.agent_name ?? fallback?.agentName ?? 'Booking agent',
  );
}

function userContextFromApi(data: ApiAccountUserContext, fallbackAgent: AgentAccessStatus): PublicUserContext {
  const agent = agentAccessFromApi(data.agent, fallbackAgent);
  if (!data.profile || data.authenticated === false) {
    return PublicUserContext.anonymous(agent);
  }
  return new PublicUserContext(
    'authenticated',
    data.profile.name || data.profile.email || '',
    data.profile.email || '',
    data.profile.phone || '',
    Boolean(data.profile.is_staff || data.profile.is_superuser || data.is_staff || data.is_superuser),
    agent,
    Boolean(data.profile.email_verified),
  );
}

const copy = {
  en: {
    navStays: 'Stays',
    navArea: 'Area',
    navBooking: 'Book',
    navAbout: 'About',
    navAccount: 'Account',
    signIn: 'Sign in',
    heroTitle: 'Vacation stays in Santo Domingo Norte.',
    heroText:
      'Apartments in Santo Domingo Norte, near Colinas del Arroyo II, Jacobo Majluta, malls, and restaurants.',
    primary: 'Start booking',
    secondary: 'Explore stays',
    proof: 'Guest rating',
    staysTitle: 'Choose your stay',
    staysText: 'Photos, property details, rules, and direct inquiries in one place.',
    areaTitle: 'More than a place to sleep',
    areaText:
      'Beyond the room: city errands, food, malls, beach-day options, and hosted support from Santo Domingo Norte.',
    bookingTitle: 'Ask first, then book with confidence',
    bookingText: '',
    agentTitle: 'Booking agent',
    agentText: 'Ask about availability, guest count, house rules, transportation, or which apartment fits your group.',
    formTitle: 'Start a reservation request',
    formText: 'Choose a stay, dates, and guest count. MLADIS will confirm availability and send the complete quote. No payment is collected with this inquiry.',
    pricePreview: 'Quote',
    stayPayment: 'Availability',
    highlights: 'Top guest highlights',
    rules: 'Apartment rules',
    mission: 'Travel with mission',
    signInToAskAgent: 'Sign in to ask agent',
    agentAction: 'Ask agent',
    inquiryFallback: 'Ask through the inquiry form',
    availabilityChoose: 'Choose a stay and dates to check availability.',
    availabilityChecking: 'Checking dates…',
    availabilityUnknown: 'Availability could not be checked just now. You can still request these dates; MLADIS will verify them before confirming.',
    availabilityNeedsConfirmation: 'No conflict appears in MLADIS records. MLADIS must confirm against the current booking-channel calendar before booking.',
    availabilityUnavailable: 'These dates are not currently available for this stay.',
    quoteRequest: 'A complete, date-specific quote is provided by MLADIS after the inquiry. Fees and deposit treatment are confirmed before booking.',
    noPaymentAtInquiry: 'No payment or deposit is collected when you send an inquiry.',
    agentLimitReached: 'Question limit reached',
    agentLimitText: 'You have reached the current question limit for this account.',
    submit: 'Send request',
    requestReceived: 'Request received',
    requestNextStep: 'MLADIS will confirm availability and send a complete quote before booking.',
    requestReference: 'Reference',
    startAnotherRequest: 'Start another request',
    autofill: 'Use my account info',
    required: 'required',
    depositTitle: 'Make secure deposit',
    depositText: 'Your inquiry is received. MLADIS will confirm availability, fees, deposit treatment, and booking terms before any payment.',
    depositAction: 'Make secure deposit',
    paymentTitle: 'Hold reservation payment',
    paymentText: 'No payment is collected with an inquiry. Payment timing and any deposit are confirmed before a reservation.',
    paymentAction: 'Hold reservation payment',
    details: 'Details',
    airbnb: 'Airbnb',
    gallery: 'Gallery',
    aboutTitle: 'Hosted stays for Santo Domingo days, family plans, and island time.',
    aboutText:
      'MLADIS gives guests a practical Santo Domingo Norte base with warm host support, access to city errands, mall corridors, restaurants, and day-trip beaches like Juan Dolio or Boca Chica.',
    aboutMission:
      'We want every stay to support a larger mission: better guest care, local opportunity, and charity work for children, education, and families who need support.',
    accountTitle: 'Your reservations',
    accountText: 'Manage requests, watch cancellation windows, review invoices, and keep your booking details in one place.',
  },
  es: {
    navStays: 'Estadías',
    navArea: 'Zona',
    navBooking: 'Reservar',
    navAbout: 'Nosotros',
    navAccount: 'Cuenta',
    signIn: 'Entrar',
    heroTitle: 'Estadías en Santo Domingo Norte.',
    heroText:
      'Apartamentos en Santo Domingo Norte, cerca de Colinas del Arroyo II, Jacobo Majluta, plazas y restaurantes.',
    primary: 'Empezar reserva',
    secondary: 'Ver estadías',
    proof: 'Valoración de huéspedes',
    staysTitle: 'Elige tu estadía',
    staysText: 'Fotos, detalles, reglas y consultas directas en un solo lugar.',
    areaTitle: 'Más que un lugar para dormir',
    areaText:
      'Más allá del cuarto: diligencias, comida, plazas, playa y apoyo anfitrión desde Santo Domingo Norte.',
    bookingTitle: 'Pregunta primero y reserva con confianza',
    bookingText: '',
    agentTitle: 'Agente de reservas',
    agentText: 'Pregunta por disponibilidad, cantidad de huéspedes, reglas, transporte o cuál apartamento te conviene.',
    formTitle: 'Iniciar solicitud de reserva',
    formText: 'Elige el apartamento, las fechas y la cantidad de huéspedes. MLADIS confirmará la disponibilidad y enviará la cotización completa. No se cobra al enviar esta consulta.',
    pricePreview: 'Cotización',
    stayPayment: 'Disponibilidad',
    highlights: 'Comentarios destacados',
    rules: 'Reglas del apartamento',
    mission: 'Viaja con misión',
    signInToAskAgent: 'Entra para preguntar al agente',
    agentAction: 'Preguntar',
    inquiryFallback: 'Consultar mediante el formulario',
    availabilityChoose: 'Elige un apartamento y fechas para consultar disponibilidad.',
    availabilityChecking: 'Consultando las fechas…',
    availabilityUnknown: 'No pudimos consultar la disponibilidad ahora. Puedes solicitar estas fechas; MLADIS las verificará antes de confirmar.',
    availabilityNeedsConfirmation: 'No aparece un conflicto en los registros de MLADIS. MLADIS debe confirmar con el calendario actual del canal de reservas antes de reservar.',
    availabilityUnavailable: 'Estas fechas no están disponibles actualmente para este apartamento.',
    quoteRequest: 'MLADIS enviará la cotización completa para esas fechas después de recibir la consulta. Los cargos y el depósito se confirman antes de reservar.',
    noPaymentAtInquiry: 'No se cobra ningún pago ni depósito al enviar una consulta.',
    agentLimitReached: 'Límite de preguntas alcanzado',
    agentLimitText: 'Has alcanzado el límite actual de preguntas para esta cuenta.',
    submit: 'Enviar solicitud',
    requestReceived: 'Recibimos tu solicitud',
    requestNextStep: 'MLADIS confirmará la disponibilidad y te enviará la cotización completa antes de reservar.',
    requestReference: 'Referencia',
    startAnotherRequest: 'Iniciar otra solicitud',
    autofill: 'Usar mi cuenta',
    required: 'requerido',
    depositTitle: 'Hacer depósito seguro',
    depositText: 'Recibimos tu consulta. MLADIS confirmará disponibilidad, cargos, depósito y condiciones antes de cualquier pago.',
    depositAction: 'Hacer depósito seguro',
    paymentTitle: 'Retener pago de reserva',
    paymentText: 'No se cobra al enviar una consulta. MLADIS confirmará el momento de pago y cualquier depósito antes de reservar.',
    paymentAction: 'Retener pago de reserva',
    details: 'Detalles',
    airbnb: 'Airbnb',
    gallery: 'Galería',
    aboutTitle: 'Estadías anfitrionas para Santo Domingo, planes familiares y tiempo de isla.',
    aboutText:
      'MLADIS ofrece una base práctica en Santo Domingo Norte con apoyo anfitrión, acceso a diligencias, plazas, restaurantes y playas como Juan Dolio o Boca Chica.',
    aboutMission:
      'Queremos que cada estadía apoye una misión mayor: mejor servicio, oportunidades locales y ayuda para niños, educación y familias que necesitan apoyo.',
    accountTitle: 'Tus reservas',
    accountText: 'Maneja solicitudes, ventanas de cancelación, facturas y detalles de reserva en un solo lugar.',
  },
};

function csrfToken() {
  const meta = document.querySelector<HTMLMetaElement>('meta[name="csrf-token"]')?.content;
  if (meta) return meta;
  const cookie = document.cookie.split('; ').find((row) => row.startsWith('csrftoken='));
  return cookie ? decodeURIComponent(cookie.split('=')[1]) : '';
}

function campaignUtmPayload() {
  const params = new URLSearchParams(window.location.search);
  const values: Record<string, string> = {};
  for (const key of ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_id']) {
    const value = params.get(key)?.trim() ?? '';
    if (/^[A-Za-z0-9._-]{1,100}$/.test(value)
      && value.replace(/\D/g, '').length < 7
      && !/^\d{4}[-_.]?\d{2}[-_.]?\d{2}$/.test(value)) values[key] = value;
  }
  return values;
}

function recordMarketingEvent(eventName: 'landing_visit' | 'inquiry_start', itemSlug = '') {
  const payload = { event_name: eventName, item_slug: itemSlug, ...campaignUtmPayload() };
  return fetch('/api/marketing/events/', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken() },
    body: JSON.stringify(payload),
  }).catch(() => undefined);
}

function currentPath() {
  return window.location.pathname;
}

function agentLoginPath(loginUrl: string) {
  const target = new URL(loginUrl, window.location.origin);
  const path = currentPath();
  if (path === '/' || /^\/stays\/[a-z0-9-]+\/$/.test(path)) {
    target.searchParams.set('next', `${path}#booking`);
  }
  return target.href;
}

function stayPath(stay: PublicStay) {
  return new URL(stay.detailUrl, window.location.origin).pathname;
}

function findStayByPath(snapshot: PublicSiteSnapshot) {
  const path = currentPath();
  const slug = path.match(/^\/stays\/([^/]+)\/?$/)?.[1];
  if (!slug) return null;
  return snapshot.stays.find((stay) => stay.slug === slug || stayPath(stay) === path) ?? null;
}

function legalKindFromPath(): LegalKind | null {
  const path = currentPath();
  if (path.startsWith('/business')) return 'business';
  if (path.startsWith('/privacy')) return 'privacy';
  if (path.startsWith('/terms')) return 'terms';
  if (path.startsWith('/data-deletion')) return 'data-deletion';
  return null;
}

function scrollToBookingSection() {
  const bookingSection = document.getElementById('booking');
  if (!bookingSection) return false;
  bookingSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
  window.setTimeout(() => bookingSection.scrollIntoView({ block: 'start' }), 120);
  return true;
}

function handleBookingLinkClick(event: { preventDefault: () => void }) {
  if (!scrollToBookingSection()) return;
  event.preventDefault();
  window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}#booking`);
}

function formatDate(value: string) {
  if (!value) return '';
  const [year, month, day] = value.split('-').map(Number);
  return new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' }).format(
    new Date(Date.UTC(year, month - 1, day)),
  );
}

function nightsBetween(checkIn: string, checkOut: string) {
  if (!checkIn || !checkOut) return 1;
  const start = new Date(`${checkIn}T00:00:00Z`).getTime();
  const end = new Date(`${checkOut}T00:00:00Z`).getTime();
  const nights = Math.round((end - start) / 86_400_000);
  return Math.max(nights || 1, 1);
}

function normaliseStayStatLabel(stat: string) {
  return stat.replace(/\bbedrooms\b/gi, 'bedrooms').replace(/\bbaths\b/gi, 'baths');
}

function stayGalleryImages(stay: PublicStay) {
  const gallery = stay.gallery.length
    ? stay.gallery
    : [{ imageUrl: stay.imageUrl, altText: stay.name, caption: stay.name }];
  const seen = new Set<string>();
  return gallery.filter((image) => {
    if (!image.imageUrl || seen.has(image.imageUrl)) return false;
    seen.add(image.imageUrl);
    return true;
  });
}

function useRotatingList<T>(items: T[], intervalMs = 5000, playing = true) {
  const [offset, setOffset] = useState(0);
  const step = useCallback((direction: number) => {
    if (items.length > 1) {
      setOffset((current) => (current + direction + items.length) % items.length);
    }
  }, [items.length]);

  useEffect(() => {
    if (!playing || items.length <= 1) return undefined;
    const intervalId = window.setInterval(() => step(1), intervalMs);
    return () => window.clearInterval(intervalId);
  }, [intervalMs, items.length, playing, step]);

  useEffect(() => {
    setOffset(0);
  }, [items]);

  const ordered = useMemo(() => {
    if (items.length <= 1) return items;
    return items.map((_, index) => items[(index + offset) % items.length]);
  }, [items, offset]);
  return { ordered, step };
}

function StayImageRotator({
  stay,
  linkUrl,
  className = '',
  defaultRotating = true,
  showControls = false,
  intervalMs = 5000,
}: {
  stay: PublicStay;
  linkUrl: string;
  className?: string;
  defaultRotating?: boolean;
  showControls?: boolean;
  intervalMs?: number;
}) {
  const images = useMemo(() => stayGalleryImages(stay), [stay]);
  const [index, setIndex] = useState(0);
  const [rotating, setRotating] = useState(defaultRotating && images.length > 1);
  const image = images[index] ?? images[0];

  useEffect(() => {
    setIndex(0);
    setRotating(defaultRotating && images.length > 1);
  }, [defaultRotating, images.length, stay.id]);

  useEffect(() => {
    if (!rotating || images.length <= 1) return undefined;
    const intervalId = window.setInterval(() => {
      setIndex((current) => (current + 1) % images.length);
    }, intervalMs);
    return () => window.clearInterval(intervalId);
  }, [images.length, intervalMs, rotating]);

  return (
    <div className={`public-stay-rotator ${className}`}>
      <a className="public-stay-rotator__link" href={linkUrl} aria-label={`View ${stay.name}`}>
        <img src={image?.imageUrl || stay.imageUrl} alt={image?.altText || stay.name} loading="eager" />
      </a>
      {showControls && images.length > 1 && (
        <button
          type="button"
          className="public-stay-rotator__toggle"
          onClick={() => setRotating((current) => !current)}
          aria-pressed={rotating}
        >
          {rotating ? 'Pause photos' : 'Rotate photos'}
        </button>
      )}
    </div>
  );
}

function PublicSiteSkeleton() {
  return (
    <main className="public-site">
      <section className="public-hero public-skeleton">
        <span />
        <strong />
        <p />
      </section>
    </main>
  );
}

function PublicNav({
  snapshot,
  userContext,
  language,
  navOpen,
  onLanguageChange,
  onNavToggle,
}: {
  snapshot: PublicSiteSnapshot;
  userContext: PublicUserContext;
  language: Language;
  navOpen: boolean;
  onLanguageChange: (language: Language) => void;
  onNavToggle: () => void;
}) {
  const t = copy[language];
  const isAuthenticated = userContext.isAuthenticated;
  const showAdmin = isAuthenticated && userContext.isStaff === true;
  const darkLogo = document.querySelector<HTMLMetaElement>('meta[name="mladis-dark-logo"]')?.content;
  const logoUrl = snapshot.logoUrl || getConfiguredLogoUrl();

  return (
    <header className="public-nav">
      <div className="public-nav__topline">
        <button
          type="button"
          className="public-nav__toggle"
          aria-label={navOpen ? 'Collapse menu' : 'Expand menu'}
          aria-expanded={navOpen}
          onClick={onNavToggle}
        >
          <Menu size={20} />
        </button>
        <a className="public-brand" href="/">
          {darkLogo ? <picture>
            <source media="(prefers-color-scheme: dark)" srcSet={darkLogo} />
            <img src={logoUrl} alt={snapshot.siteName} />
          </picture> : <img src={logoUrl} alt={snapshot.siteName} />}
          <strong>{snapshot.siteName}</strong>
        </a>
      </div>
      <nav aria-label="Primary">
        <a href="/#stays"><Home size={17} /><span>{t.navStays}</span></a>
        <a href="/#area"><MapPin size={17} /><span>{t.navArea}</span></a>
        <a href="/about/"><HeartHandshake size={17} /><span>{t.navAbout}</span></a>
        <a href="#booking" onClick={handleBookingLinkClick}><CalendarDays size={17} /><span>{t.navBooking}</span></a>
      </nav>
      <div className="public-nav__actions">
        <button type="button" onClick={() => onLanguageChange(language === 'en' ? 'es' : 'en')}>
          <Globe2 size={16} /> <span>{language === 'en' ? 'ES' : 'EN'}</span>
        </button>

        {isAuthenticated ? (
          <>
            <a href="/accounts/" title={userContext.displayName ? `Signed in as ${userContext.displayName}` : 'Signed in'}>
              <Home size={16} /> <span>{t.navAccount}</span>
            </a>
            {showAdmin && (
              <a href="/ops/admin/">
                <ShieldCheck size={16} /> <span>Admin</span>
              </a>
            )}
            <form method="post" action="/accounts/logout/" className="public-nav-logout">
              <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken()} />
              <button type="submit">
                <LogIn size={16} /> <span>Sign out</span>
              </button>
            </form>
          </>
        ) : (
          <>
            <a href="/accounts/login/?next=/accounts/">
              <LogIn size={16} /> <span>{userContext.status === 'checking' ? 'Checking...' : t.signIn}</span>
            </a>
          </>
        )}
      </div>
    </header>
  );
}

const reviewCategories: ReadonlyArray<readonly [PublicRatingCategory, string, string]> = [
  ['accuracy', 'Accuracy', 'Exactitud'],
  ['check_in', 'Check-in', 'Llegada'],
  ['cleanliness', 'Cleanliness', 'Limpieza'],
  ['communication', 'Communication', 'Comunicaci\u00f3n'],
  ['location', 'Location', 'Ubicaci\u00f3n'],
  ['value', 'Value', 'Relaci\u00f3n calidad-precio'],
];

function hasGuestRating(stay: PublicStay) {
  return stay.hasGuestRating;
}

function StayGuestRating({ stay, language, presentation = 'inline', showCount = true }: {
  stay: PublicStay;
  language: Language;
  presentation?: 'inline' | 'stars' | 'badge';
  showCount?: boolean;
}) {
  const count = stay.reviewCount;
  if (!count || !hasGuestRating(stay)) return null;
  const locale = language === 'es' ? 'es-DO' : 'en-US';
  const score = Number(stay.rating).toLocaleString(locale, { minimumFractionDigits: 2 });
  const reviews = language === 'es'
    ? (count === 1 ? 'rese\u00f1a en Airbnb' : 'rese\u00f1as en Airbnb')
    : (count === 1 ? 'Airbnb review' : 'Airbnb reviews');
  const label = `${score}/5 · ${count.toLocaleString(locale)} ${reviews}`;
  if (presentation === 'badge') {
    return <span className="public-guest-rating public-guest-rating--badge" aria-label={label} title={label}><Star aria-hidden="true" size={14} fill="currentColor" /><b>{score}</b></span>;
  }
  if (presentation === 'stars') {
    return <span className="public-guest-rating public-guest-rating--stars public-home-loved-card__rating" aria-label={label}><HomeStars /><b className="public-rating-highlight__score">{score}</b>{showCount && <span>{language === 'es' ? 'de' : 'from'} {count.toLocaleString(locale)} {reviews}</span>}</span>;
  }
  return (
    <span className="public-guest-rating">
      <Star aria-hidden="true" size={15} />
      <strong>{score}/5</strong>
      <span>{count.toLocaleString(locale)} {reviews}</span>
    </span>
  );
}

function GuestRatingSpotlight({ stays, language, homeCard = false }: {
  stays: readonly PublicStay[];
  language: Language;
  homeCard?: boolean;
}) {
  const items = useMemo(() => stays.filter(hasGuestRating), [stays]);
  const [playing, setPlaying] = useState(() => !window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const [hovered, setHovered] = useState(false);
  useEffect(() => {
    const preference = window.matchMedia('(prefers-reduced-motion: reduce)');
    const onChange = (event: MediaQueryListEvent) => {
      if (event.matches) setPlaying(false);
    };
    preference.addEventListener('change', onChange);
    return () => preference.removeEventListener('change', onChange);
  }, []);
  const { ordered: [current], step } = useRotatingList(items, 5000, playing && !hovered);
  if (!current) return null;

  const es = language === 'es';
  const title = es
    ? (homeCard ? 'Favorito de los hu\u00e9spedes' : 'Valoraci\u00f3n de hu\u00e9spedes')
    : (homeCard ? 'Loved by guests' : 'Guest rating');
  const previous = es ? 'Valoraci\u00f3n anterior' : 'Previous rating';
  const next = es ? 'Siguiente valoraci\u00f3n' : 'Next rating';
  const toggle = playing
    ? (es ? 'Pausar valoraciones' : 'Pause ratings')
    : (es ? 'Reanudar valoraciones' : 'Resume ratings');
  const Card = homeCard ? 'article' : 'section';
  const summary = reviewCategories
    .filter(([key]) => key === 'cleanliness' || key === 'communication')
    .filter(([key]) => current.ratingBreakdown[key])
    .map(([key, en, spanish]) => `${es ? spanish : en}: ${Number(current.ratingBreakdown[key]).toLocaleString(es ? 'es-DO' : 'en-US', { minimumFractionDigits: 2 })}/5`)
    .join(' · ');
  const reviewLabel = `${current.reviewCount} ${es
    ? (current.reviewCount === 1 ? 'rese\u00f1a en Airbnb' : 'rese\u00f1as en Airbnb')
    : (current.reviewCount === 1 ? 'Airbnb review' : 'Airbnb reviews')}`;
  return (
    <Card
      className={homeCard ? 'public-home-loved-card' : 'public-guest-spotlight'}
      aria-label={title}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      onFocus={(event) => {
        if (event.target.matches(':focus-visible') && !event.currentTarget.contains(event.relatedTarget)) setPlaying(false);
      }}
    >
      <span className={homeCard ? 'public-home-loved-card__avatar' : 'public-guest-spotlight__avatar'} aria-hidden="true">
        <img src={current.imageUrl} alt="" loading="lazy" />
      </span>
      <div className="public-rotating-rating__content">
        <div aria-live={playing ? 'off' : 'polite'} aria-atomic="true">
          {homeCard && <strong>{title}</strong>}
          <StayGuestRating stay={current} language={language} presentation="stars" showCount={false} />
          <strong className="public-rotating-rating__stay">{formatStayName(current.name)}</strong>
          <p className="public-rating-highlight__summary">{summary || reviewLabel}</p>
        </div>
      </div>
      <div className="public-rating-highlight__source">
        <a href={current.airbnbUrl} target="_blank" rel="noreferrer" className="public-rating-highlight__attribution">{reviewLabel}</a>
        {items.length > 1 && <div className="public-rotating-rating__controls">
          <button type="button" aria-label={previous} title={previous} onClick={() => { setPlaying(false); step(-1); }}>
            <ChevronLeft aria-hidden="true" size={16} />
          </button>
          <button type="button" aria-label={toggle} title={toggle} onClick={() => setPlaying((value) => !value)}>
            {playing ? <Pause aria-hidden="true" size={15} /> : <Play aria-hidden="true" size={15} />}
          </button>
          <button type="button" aria-label={next} title={next} onClick={() => { setPlaying(false); step(1); }}>
            <ChevronRight aria-hidden="true" size={16} />
          </button>
        </div>}
      </div>
    </Card>
  );
}

function HomeStars() {
  return (
    <span className="public-home-v5-stars" aria-hidden="true">
      {Array.from({ length: 5 }, (_, index) => <Star key={index} size={15} fill="currentColor" />)}
    </span>
  );
}

function HomeLovedGuestsCard({ stays, language }: { stays: readonly PublicStay[]; language: Language }) {
  return <GuestRatingSpotlight stays={stays} language={language} homeCard />;
}

function StayRatingBreakdown({ stay, language }: { stay: PublicStay; language: Language }) {
  const entries = reviewCategories.filter(([key]) => stay.ratingBreakdown[key]);
  if (!stay.rating || entries.length === 0) return null;
  const locale = language === 'es' ? 'es-DO' : 'en-US';
  return (
    <section className="public-section public-rating-breakdown" aria-labelledby="public-rating-heading">
      <h2 id="public-rating-heading">{language === 'es' ? 'Valoraciones en Airbnb' : 'Airbnb ratings by category'}</h2>
      <dl>
        {entries.map(([key, en, es]) => (
          <div key={key}>
            <dt>{language === 'es' ? es : en}</dt>
            <dd>{Number(stay.ratingBreakdown[key]).toLocaleString(locale, { minimumFractionDigits: 2 })}/5</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

type StayCardProps = { stay: PublicStay; language: Language } & (
  | { variant?: 'listing' }
  | { variant: 'hero'; snapshot: PublicSiteSnapshot; userContext: PublicUserContext }
  | { variant: 'map'; index: number }
);

function StayCard(props: StayCardProps) {
  const { stay, language } = props;
  const t = copy[language];
  const displayName = formatStayName(stay.name);
  if (props.variant === 'map') {
    return (
      <a className={`public-home-v5-stay-marker public-home-v5-stay-marker--${props.index + 1}`} data-stay-id={stay.id} data-stay-card="map" href={stay.detailUrl} title={`View ${displayName}`}>
        <img src={stay.imageUrl} alt="" /><span><strong>{displayName}</strong><small><StayGuestRating stay={stay} language={language} presentation="badge" />{stay.statList.slice(0, 2).map(normaliseStayStatLabel).join(' · ')}</small></span>
      </a>
    );
  }
  if (props.variant === 'hero') {
    return (
      <article className="public-hero__stay public-home-v5-hero-card" data-stay-id={stay.id} data-stay-card="hero">
        {stay.hasGuestRating && <><span className="public-home-v5-favorite"><HeartHandshake size={15} /> {language === 'es' ? 'Valorado por hu\u00e9spedes' : 'Rated by guests'}</span><b className="public-home-v5-rating-badge"><StayGuestRating stay={stay} language={language} presentation="badge" /></b></>}
        <StayImageRotator stay={stay} linkUrl={stay.detailUrl} className="public-stay-rotator--hero" defaultRotating showControls={false} />
        <div className="public-home-v5-hero-card__body">
          <span>{t.proof}</span>
          <a className="public-home-v5-hero-card__title-link" href={stay.detailUrl}><h2>{displayName}</h2></a>
          <p><StayGuestRating stay={stay} language={language} presentation="stars" /></p>
          <div className="public-hero__stay-metrics">{stay.statList.slice(0, 3).map(stat => <b key={stat}>{normaliseStayStatLabel(stat)}</b>)}</div>
          <div className="public-home-v5-hero-card__split">
            <strong><span>{props.snapshot.depositPolicyLabel || (language === 'es' ? 'En la cotizaci\u00f3n' : 'In your quote')}</span>{language === 'es' ? 'Dep\u00f3sito: confirmar en cotizaci\u00f3n' : 'Deposit policy: confirmed in quote'}</strong>
            <strong><span>{props.userContext.agent.questionLimit > 0 ? `${props.userContext.agent.questionLimit}/user` : (language === 'es' ? 'Sin l\u00edmite' : 'No limit')}</span>{language === 'es' ? 'L\u00edmite del agente' : 'Agent limit'}</strong>
          </div>
        </div>
      </article>
    );
  }
  return (
    <article className="public-stay-card" data-stay-id={stay.id} data-stay-card="listing">
      <StayImageRotator stay={stay} linkUrl={stay.detailUrl} className="public-stay-rotator--card" />
      <div className="public-stay-card__body">
        <div>
          <h3>{displayName}</h3>
          <p>{stay.headline || stay.description}</p>
        </div>
        <div className="public-stay-card__stats">
          <StayGuestRating stay={stay} language={language} presentation="badge" />
          {stay.statList.slice(0, 3).map((stat) => <span key={stat}>{stat}</span>)}
        </div>
        <div className="public-stay-card__actions">
          <a href={stay.detailUrl}>{t.details}</a>
          <a href={stay.airbnbUrl} target="_blank" rel="noreferrer">{t.airbnb}</a>
        </div>
      </div>
    </article>
  );
}

function HomeStayGrid({ stays, language }: { stays: PublicStay[]; language: Language }) {
  return (
    <div className="public-stay-grid public-stay-grid--rotating">
      {stays.map((stay) => <StayCard stay={stay} language={language} key={stay.id} />)}
    </div>
  );
}

function LegacyAgentPrompt({
  stay,
  token,
  agent,
  language,
}: {
  stay?: PublicStay | null;
  token: string;
  agent: AgentAccessStatus;
  language: Language;
}) {
  const [agentMessage, setAgentMessage] = useState('');
  const [agentReply, setAgentReply] = useState('');
  const [agentBusy, setAgentBusy] = useState(false);
  const [agentAccess, setAgentAccess] = useState(agent);
  const t = copy[language];
  const replyPresentation = useMemo(() => AgentReplyPresentation.fromText(agentReply), [agentReply]);

  useEffect(() => {
    setAgentAccess(agent);
  }, [agent]);

  async function askAgent(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!agentAccess.canAsk) return;
    const message = agentMessage.trim();
    if (!message) return;
    setAgentBusy(true);
    setAgentReply('');
    try {
      const response = await fetch('/api/agent/', {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': token,
        },
        body: JSON.stringify({
          message,
          item_id: stay?.id,
          session_id: window.sessionStorage.getItem('mladis_agent_session') || undefined,
        }),
      });
      const data = await response.json() as Partial<ApiAgentAccess> & {
        reply?: string; error?: string; session_id?: string; agent?: ApiAgentAccess;
      };
      if (data.session_id) window.sessionStorage.setItem('mladis_agent_session', data.session_id);
      if (response.status === 401 || response.status === 429) {
        // Agent denials return the access projection at the top level.
        setAgentAccess(agentAccessFromApi(data, agentAccess));
        return;
      }
      if (data.agent) {
        setAgentAccess(agentAccessFromApi(data.agent, agentAccess));
      }
      setAgentReply(data.reply || data.error || 'The agent did not return a reply yet.');
    } catch {
      setAgentReply('I could not reach the agent API from this browser session.');
    } finally {
      setAgentBusy(false);
    }
  }

  if (!agentAccess.isAuthenticated) {
    return (
      <div className="public-agent-prompt">
        <a className="public-agent-action" href={agentLoginPath(agentAccess.loginUrl)}><LogIn size={15} /> {t.signInToAskAgent}</a>
        <a className="public-agent-fallback" href="#booking-request-form">{t.inquiryFallback}</a>
      </div>
    );
  }

  return (
    <>
      {agentAccess.canAsk ? <form className="public-agent-prompt" onSubmit={askAgent}>
        <label>
          <MessageSquareText size={16} />
          <textarea
            name="message"
            value={agentMessage}
            onChange={(event) => setAgentMessage(event.target.value)}
            maxLength={AGENT_MESSAGE_LIMIT}
            placeholder={AGENT_MESSAGE_PLACEHOLDER}
          />
        </label>
        <small className="public-agent-prompt__count">{agentMessage.length} / {AGENT_MESSAGE_LIMIT}</small>
        <button type="submit" disabled={agentBusy}><Send size={15} /> {agentBusy ? 'Asking...' : t.agentAction}</button>
      </form> : (
        <div className="public-agent-prompt">
          <p className="public-agent-reply">{t.agentLimitText}</p>
          <a className="public-agent-fallback" href="#booking-request-form">{t.inquiryFallback}</a>
        </div>
      )}
      {agentReply && (
        <div className="public-agent-reply" role="status" aria-live="polite">
          {replyPresentation.blocks.map((block, index) => {
            if (block.kind === 'heading') {
              return <h4 key={`${block.kind}-${index}`}>{block.text}</h4>;
            }
            if (block.kind === 'step') {
              return (
                <div className="public-agent-reply__item" key={`${block.kind}-${index}`}>
                  <span aria-hidden="true">{block.marker}</span>
                  <p>{block.text}</p>
                </div>
              );
            }
            if (block.kind === 'bullet') {
              return (
                <div className="public-agent-reply__item public-agent-reply__item--bullet" key={`${block.kind}-${index}`}>
                  <span aria-hidden="true">•</span>
                  <p>{block.text}</p>
                </div>
              );
            }
            return <p key={`${block.kind}-${index}`}>{block.text}</p>;
          })}
        </div>
      )}
    </>
  );
}

function AgentBookingSection({
  snapshot,
  userContext,
  stay,
  language,
  guestRatings,
}: {
  snapshot: PublicSiteSnapshot;
  userContext: PublicUserContext;
  stay?: PublicStay | null;
  language: Language;
  guestRatings?: 'home' | 'stay';
}) {
  const t = copy[language];
  const spotlightStays = useMemo(
    () => guestRatings === 'home' ? snapshot.stays : guestRatings === 'stay' && stay ? [stay] : [],
    [guestRatings, snapshot.stays, stay],
  );
  const token = csrfToken();
  const submitted = new URLSearchParams(window.location.search).get('submitted') === '1';
  const [draft, setDraft] = useState(() => ReservationRequestDraft.forStay(stay?.id));
  const [requestReference, setRequestReference] = useState<string | null>(null);
  const [requestErrors, setRequestErrors] = useState<string[]>([]);
  const [requestBusy, setRequestBusy] = useState(false);
  const submissionLocked = useRef(false);
  const requestHeading = useRef<HTMLHeadingElement>(null);
  const [availability, setAvailability] = useState<'idle' | 'checking' | 'confirmation_required' | 'unavailable' | 'unknown'>('idle');
  const trackedInquiryStarts = useRef(new Set<string>());
  const selectedStay = useMemo(
    () => snapshot.stays.find((availableStay) => String(availableStay.id) === draft.item) ?? null,
    [draft.item, snapshot.stays],
  );
  const guestLimit = selectedStay?.maxGuests ?? null;
  const guestsNumber = Math.max(Number(draft.guests) || 1, 1);
  const overGuestLimit = Boolean(guestLimit && guestsNumber > guestLimit);

  useEffect(() => {
    if (requestReference) requestHeading.current?.focus();
  }, [requestReference]);

  useEffect(() => {
    setDraft((currentDraft) => {
      const itemValue = stay?.id ? String(stay.id) : currentDraft.item;
      const nextStay = snapshot.stays.find((availableStay) => String(availableStay.id) === itemValue) ?? null;
      return currentDraft.withField('item', itemValue);
    });
  }, [snapshot.stays, stay?.id]);

  useEffect(() => {
    if (!selectedStay || !draft.checkIn || !draft.checkOut || draft.checkOut <= draft.checkIn || overGuestLimit) {
      setAvailability('idle');
      return undefined;
    }
    const controller = new AbortController();
    setAvailability('checking');
    const timer = window.setTimeout(() => {
      const params = new URLSearchParams({
        slug: selectedStay.slug,
        check_in: draft.checkIn,
        check_out: draft.checkOut,
        guests: String(guestsNumber),
      });
      fetch(`/api/public/stay-availability/?${params}`, { credentials: 'same-origin', signal: controller.signal })
        .then(async (response) => {
          const data = await response.json() as { ok?: boolean; availability_status?: string };
          if (!response.ok || !data.ok) throw new Error('availability unavailable');
          setAvailability(data.availability_status === 'unavailable' ? 'unavailable' : 'confirmation_required');
        })
        .catch((error: unknown) => {
          if (!(error instanceof DOMException && error.name === 'AbortError')) setAvailability('unknown');
        });
    }, 250);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [selectedStay, draft.checkIn, draft.checkOut, guestsNumber, overGuestLimit]);

  function updateDraft(field: ReservationRequestField, value: string) {
    setDraft((currentDraft) => {
      const nextDraft = currentDraft.withField(field, value);
      if (field !== 'item') return nextDraft;
      const nextStay = snapshot.stays.find((availableStay) => String(availableStay.id) === value) ?? null;
      return nextDraft;
    });
  }

  function autofillAccount() {
    setDraft((currentDraft) => currentDraft.withAccount(userContext));
  }

  function trackInquiryStart() {
    if (!selectedStay || trackedInquiryStarts.current.has(selectedStay.slug)) return;
    trackedInquiryStarts.current.add(selectedStay.slug);
    void recordMarketingEvent('inquiry_start', selectedStay.slug);
  }

  async function submitReservationRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submissionLocked.current) return;
    submissionLocked.current = true;
    let completed = false;
    setRequestBusy(true);
    setRequestErrors([]);
    try {
      const response = await fetch('/inquiries/', {
        method: 'POST',
        credentials: 'include',
        headers: {
          Accept: 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': token,
        },
        body: draft.toFormData(token),
      });
      const data = await response.json() as {
        ok?: boolean;
        inquiry?: CreatedReservationRequest;
        errors?: Record<string, string[]>;
      };
      if (!response.ok || !data.ok || !data.inquiry?.request_key) {
        const errors = Object.entries(data.errors || {}).flatMap(([field, values]) => values.map((value) => `${field}: ${value}`));
        setRequestErrors(errors.length ? errors : ['Could not send this request yet. Check the required fields.']);
        return;
      }
      completed = true;
      setRequestReference(data.inquiry.request_key);
    } catch {
      setRequestErrors(['Could not reach the reservation request service from this browser session.']);
    } finally {
      if (!completed) submissionLocked.current = false;
      setRequestBusy(false);
    }
  }

  function startAnotherRequest() {
    submissionLocked.current = false;
    setDraft(ReservationRequestDraft.forStay(stay?.id));
    setRequestReference(null);
    setRequestErrors([]);
    requestAnimationFrame(() => requestHeading.current?.focus());
  }

  return (
    <section id="booking" className="public-section public-booking">
      <div className="public-booking__grid">
        <article className="public-agent-card">
          <header className="public-agent-card__header">
            <div>
              <h2>{t.bookingTitle}</h2>
              <p>Our local experts are here to help you plan the perfect stay.</p>
            </div>
            <Headphones size={19} />
          </header>
          <span><Bot size={19} /> {t.agentTitle}</span>
          <p>{t.agentText}</p>
          <LegacyAgentPrompt stay={stay} token={token} agent={userContext.agent} language={language} />
          {stay && (
            <div className="public-agent-card__rules">
              <AgentRulesTabs stay={stay} language={language} />
            </div>
          )}
        </article>

        <div className="public-booking__form-stack">
        {spotlightStays.length > 0 && <GuestRatingSpotlight stays={spotlightStays} language={language} />}
        <div id="booking-request-form" />
        {requestReference ? (
          <div className="public-booking-form">
            <div className="public-success">
              <h3 ref={requestHeading} tabIndex={-1}>{t.requestReceived}</h3>
              <p>{t.requestReference}: <strong>{requestReference}</strong></p>
            </div>
            <p>{t.requestNextStep}</p>
            <button type="button" onClick={startAnotherRequest}>{t.startAnotherRequest}</button>
          </div>
        ) : (
        <form className="public-booking-form" method="post" action="/inquiries/" onSubmit={submitReservationRequest} onFocusCapture={trackInquiryStart}>
          <input type="hidden" name="csrfmiddlewaretoken" value={token} />
          <div className="public-booking-form__header">
            <div>
              <h3 ref={requestHeading} tabIndex={-1}>{t.formTitle}</h3>
              <p>{t.formText}</p>
            </div>
            {userContext.isAuthenticated && (
              <button className="public-booking-form__autofill" type="button" onClick={autofillAccount}>
                <PencilLine size={15} /> {t.autofill}
              </button>
            )}
          </div>
          {submitted && <p className="public-success">Your inquiry was received. MLADIS will verify availability and send the complete quote before booking.</p>}
          {requestErrors.length > 0 && (
            <div className="public-error-list">
              {requestErrors.map((error) => <p key={error}>{error}</p>)}
            </div>
          )}
          <label>
            Stay
            <select name="item" value={draft.item} onChange={(event) => updateDraft('item', event.target.value)}>
              <option value="">Flexible / help me choose</option>
              {snapshot.stays.map((availableStay) => (
                <option value={availableStay.id} key={availableStay.id}>{availableStay.name.replace(/^MLADIS\s+/i, '')}</option>
              ))}
            </select>
          </label>
          <div className="public-form-row">
            <label><span className="public-label-text">Name <span className="public-required" aria-label={t.required}>*</span></span><input name="guest_name" value={draft.guestName} onChange={(event) => updateDraft('guest_name', event.target.value)} required /></label>
            <label>Phone <span className="public-optional">optional now</span><input name="phone" value={draft.phone} onChange={(event) => updateDraft('phone', event.target.value)} autoComplete="tel" /></label>
          </div>
          <label><span className="public-label-text">Email <span className="public-required" aria-label={t.required}>*</span></span><input type="email" name="email" value={draft.email} onChange={(event) => updateDraft('email', event.target.value)} autoComplete="email" required /></label>
          <div className="public-form-row">
            <label><span className="public-label-text">Check in <span className="public-required" aria-label={t.required}>*</span></span><input type="date" name="check_in" value={draft.checkIn} onChange={(event) => updateDraft('check_in', event.target.value)} required /></label>
            <label><span className="public-label-text">Check out <span className="public-required" aria-label={t.required}>*</span></span><input type="date" name="check_out" value={draft.checkOut} onChange={(event) => updateDraft('check_out', event.target.value)} required /></label>
          </div>
          <div className="public-form-row">
            <label><span className="public-label-text"><Users size={15} /> Guests <span className="public-required" aria-label={t.required}>*</span></span><input type="number" name="guests" min="1" max={guestLimit ?? undefined} value={draft.guests} onChange={(event) => updateDraft('guests', event.target.value)} required /></label>
          </div>
          <div className="public-price-preview" aria-live="polite">
            <div className="public-price-preview__box public-price-preview__box--quote">
              <span>{t.pricePreview}</span>
              <strong>{t.quoteRequest}</strong>
              <small>{t.noPaymentAtInquiry}</small>
            </div>
            <div className="public-price-preview__box public-price-preview__box--payment">
              <span>{t.stayPayment}</span>
              <strong>{availability === 'checking' ? t.availabilityChecking : availability === 'confirmation_required' ? t.availabilityNeedsConfirmation : availability === 'unavailable' ? t.availabilityUnavailable : availability === 'unknown' ? t.availabilityUnknown : t.availabilityChoose}</strong>
              <small>Availability is rechecked when your inquiry is submitted.</small>
            </div>
          </div>
          {overGuestLimit && (
            <p className="public-deposit-modal__error" role="alert">This stay allows up to {guestLimit} guests.</p>
          )}
          <label>Notes<textarea name="message" rows={3} value={draft.message} onChange={(event) => updateDraft('message', event.target.value)} /></label>
          <button type="submit" disabled={requestBusy || overGuestLimit || availability === 'checking' || availability === 'unavailable'}><Send size={16} /> {requestBusy ? 'Sending...' : t.submit}</button>
        </form>
        )}
        </div>
      </div>
    </section>
  );
}

function DepositHoldModal({
  request,
  token,
  onClose,
}: {
  request: CreatedReservationRequest;
  token: string;
  onClose: () => void;
  language: Language;
}) {
  type PaymentProvider = 'stripe' | 'paypal';
  const [provider, setProvider] = useState<PaymentProvider>('stripe');
  const [paymentChoice, setPaymentChoice] = useState<'deposit' | 'combined'>('deposit');
  const [acceptedDocuments, setAcceptedDocuments] = useState({
    rules: request.documents_accepted,
    terms: request.documents_accepted,
  });
  const [isStartingCheckout, setIsStartingCheckout] = useState(false);
  const [checkoutError, setCheckoutError] = useState('');
  const processingToday = paymentChoice === 'combined' ? request.display_total : request.display_deposit;
  const laterCharge = paymentChoice === 'combined' ? '$0.00 USD' : request.display_reservation_payment;
  const allDocumentsAccepted = acceptedDocuments.rules && acceptedDocuments.terms;
  const checkoutUrl = paymentChoice === 'combined'
    ? request.reservation_payment_checkout_url || '/payments/checkout/'
    : request.deposit_checkout_url || '/deposits/checkout/';

  function selectPaymentChoice(nextChoice: 'deposit' | 'combined') {
    setPaymentChoice(nextChoice);
    if (nextChoice === 'combined' && provider === 'paypal') {
      setProvider('stripe');
    }
  }

  function selectProvider(nextProvider: PaymentProvider) {
    setProvider(nextProvider);
    if (nextProvider === 'paypal') {
      setPaymentChoice('deposit');
    }
  }

  function recordAcceptedDocument(kind: 'rules' | 'terms') {
    setAcceptedDocuments((current) => ({ ...current, [kind]: true }));
  }

  function normalizeAcceptedDocumentKind(kind?: string): 'rules' | 'terms' | null {
    if (kind === 'property_rules' || kind === 'rules') return 'rules';
    if (kind === 'damage_terms' || kind === 'terms') return 'terms';
    return null;
  }

  useEffect(() => {
    function applyStoredAcceptance() {
      try {
        const raw = window.sessionStorage.getItem('mladis-policy-accepted');
        if (!raw) return;
        window.sessionStorage.removeItem('mladis-policy-accepted');
        const payload = JSON.parse(raw) as { kind?: string };
        const kind = normalizeAcceptedDocumentKind(payload.kind);
        if (kind) recordAcceptedDocument(kind);
      } catch {
        window.sessionStorage.removeItem('mladis-policy-accepted');
      }
    }

    function handleAcceptedMessage(event: MessageEvent) {
      if (event.origin !== window.location.origin) return;
      const payload = event.data as { type?: string; kind?: string };
      if (!payload || payload.type !== 'mladis-policy-accepted') return;
      const kind = normalizeAcceptedDocumentKind(payload.kind);
      if (kind) recordAcceptedDocument(kind);
    }

    applyStoredAcceptance();
    window.addEventListener('message', handleAcceptedMessage);
    window.addEventListener('focus', applyStoredAcceptance);
    return () => {
      window.removeEventListener('message', handleAcceptedMessage);
      window.removeEventListener('focus', applyStoredAcceptance);
    };
  }, []);

  function openPolicyDocument(kind: 'rules' | 'terms') {
    const url = kind === 'rules' ? request.property_rules_url : request.damage_terms_url;
    const opened = window.open(
      url,
      `mladis-${kind}-document`,
      'popup=yes,width=1280,height=860',
    );
    if (!opened) {
      window.location.href = url;
    }
  }

  async function startDepositCheckout(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsStartingCheckout(true);
    setCheckoutError('');
    const formData = new FormData(event.currentTarget);
    formData.set('payment_provider', provider);
    formData.set('payment_choice', paymentChoice);
    formData.set('property_rules_accepted', acceptedDocuments.rules ? '1' : '');
    formData.set('damage_terms_accepted', acceptedDocuments.terms ? '1' : '');

    try {
      const response = await fetch(checkoutUrl, {
        method: 'POST',
        credentials: 'include',
        headers: {
          Accept: 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': token,
        },
        body: formData,
      });
      const data = await response.json() as DepositCheckoutResponse;
      if (response.ok && data.ok && data.checkout_url) {
        window.location.assign(data.checkout_url);
        return;
      }
      const validationErrors = Object.entries(data.errors || {})
        .flatMap(([field, values]) => values.map((value) => `${field}: ${value}`));
      setCheckoutError(validationErrors[0] || data.message || 'The secure deposit checkout could not be started.');
    } catch {
      setCheckoutError('Could not reach the secure deposit checkout service from this browser session.');
    } finally {
      setIsStartingCheckout(false);
    }
  }

  return (
    <div className="public-modal-backdrop" role="presentation">
      <article className="public-deposit-modal public-payment-modal" role="dialog" aria-modal="true" aria-labelledby="deposit-modal-title">
        <header className="public-deposit-modal__header">
          <div className="public-deposit-modal__title-row">
            <div>
              <span className="public-deposit-modal__request"><FileText size={17} /> {request.request_key}</span>
              <div className="public-deposit-modal__headline">
                <span className="public-deposit-modal__lock"><ShieldCheck size={26} /></span>
                <div>
                  <h2 id="deposit-modal-title">Complete secure payment</h2>
                  <p>Your request is saved. Choose how you&apos;d like to pay and review the property rules before continuing.</p>
                </div>
              </div>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Close deposit form">
            <X size={24} />
          </button>
        </header>
        <div className="public-deposit-modal__summary">
          <div className="public-deposit-modal__summary-card public-deposit-modal__summary-card--stay">
            <Home size={22} />
            <span>Stay</span>
            <strong>{formatStayName(request.stay_name)}</strong>
          </div>
          <div className="public-deposit-modal__summary-card public-deposit-modal__summary-card--dates">
            <CalendarDays size={22} />
            <span>Dates</span>
            <strong>{request.check_in} to {request.check_out}</strong>
          </div>
          <div className="public-deposit-modal__summary-card public-deposit-modal__summary-card--guests">
            <Users size={22} />
            <span>Guests</span>
            <strong>{request.guests}</strong>
          </div>
          <div className="public-deposit-modal__summary-card public-deposit-modal__summary-card--deposit">
            <ShieldCheck size={22} />
            <span>Damage deposit</span>
            <strong>{request.display_deposit}</strong>
          </div>
          <div className="public-deposit-modal__summary-card public-deposit-modal__summary-card--charge">
            <ReceiptText size={22} />
            <span>Stay charge</span>
            <strong>{request.display_reservation_payment}</strong>
          </div>
        </div>
        <form className="public-deposit-modal__form" method="post" action={checkoutUrl} onSubmit={startDepositCheckout}>
          <input type="hidden" name="csrfmiddlewaretoken" value={token} />
          <input type="hidden" name="inquiry_id" value={request.id} />
          <input type="hidden" name="item" value={request.item_id ?? ''} />
          <input type="hidden" name="guest_name" value={request.guest_name} />
          <input type="hidden" name="email" value={request.email} />
          <input type="hidden" name="payment_choice" value={paymentChoice} />
          <input type="hidden" name="property_rules_accepted" value={acceptedDocuments.rules ? '1' : ''} />
          <input type="hidden" name="damage_terms_accepted" value={acceptedDocuments.terms ? '1' : ''} />
          <div className="public-deposit-modal__grid">
            <div className="public-deposit-modal__column">
              <section className="public-deposit-modal__section">
                <h3><span>1</span>Choose how you want to pay</h3>
                <button
                  type="button"
                  className={`public-deposit-modal__option${paymentChoice === 'deposit' ? ' public-deposit-modal__option--selected' : ''}`}
                  onClick={() => selectPaymentChoice('deposit')}
                >
                  <input type="radio" checked={paymentChoice === 'deposit'} readOnly />
                  <span className="public-deposit-modal__option-icon"><ShieldCheck size={30} /></span>
                  <span className="public-deposit-modal__option-copy"><strong>Pay deposit only now</strong><small>Hold the refundable damage deposit now. The stay charge will be collected later.</small></span>
                  <b className="public-deposit-modal__price-pill">{request.display_deposit}<small>today</small></b>
                </button>
                <button
                  type="button"
                  className={`public-deposit-modal__option${paymentChoice === 'combined' ? ' public-deposit-modal__option--selected' : ''}`}
                  onClick={() => selectPaymentChoice('combined')}
                >
                  <input type="radio" checked={paymentChoice === 'combined'} readOnly />
                  <span className="public-deposit-modal__option-icon public-deposit-modal__option-icon--purple"><CreditCard size={30} /></span>
                  <span className="public-deposit-modal__option-copy"><strong>Pay stay + deposit together</strong><small>Make one payment now to avoid paying twice.</small></span>
                  <b className="public-deposit-modal__price-pill public-deposit-modal__price-pill--purple">{request.display_total}<small>today</small></b>
                </button>
              </section>
              <section className="public-deposit-modal__section">
                <h3><span>2</span>Read and accept required documents</h3>
                <p className="public-deposit-modal__notice">You must open each document and accept it inside the document window before continuing.</p>
                <p className="public-deposit-modal__info"><Info size={16} /> This form updates automatically after you click Accept inside each document.</p>
                <button
                  type="button"
                  className="public-deposit-modal__doc-row"
                  onClick={() => openPolicyDocument('rules')}
                >
                  <FileText size={23} />
                  <span><strong>View {request.property_rules_title || 'Property Rules'} <ArrowUpRight size={15} /></strong><small>(opens in a new window)</small></span>
                  <b className={`public-deposit-modal__status${acceptedDocuments.rules ? ' public-deposit-modal__status--accepted' : ' public-deposit-modal__status--pending'}`}>
                    {acceptedDocuments.rules ? <CheckCircle2 size={14} /> : <XCircle size={14} />} {acceptedDocuments.rules ? 'Accepted' : 'Pending acceptance'}
                  </b>
                </button>
                <button
                  type="button"
                  className="public-deposit-modal__doc-row"
                  onClick={() => openPolicyDocument('terms')}
                >
                  <FileText size={23} />
                  <span><strong>View {request.damage_terms_title || 'Damage Deposit Hold Terms'} <ArrowUpRight size={15} /></strong><small>(opens in a new window)</small></span>
                  <b className={`public-deposit-modal__status${acceptedDocuments.terms ? ' public-deposit-modal__status--accepted' : ' public-deposit-modal__status--pending'}`}>
                    {acceptedDocuments.terms ? <CheckCircle2 size={14} /> : <XCircle size={14} />} {acceptedDocuments.terms ? 'Accepted' : 'Pending acceptance'}
                  </b>
                </button>
                <p className="public-deposit-modal__locked"><ShieldCheck size={15} /> Both documents must show Accepted to continue.</p>
              </section>
            </div>
            <div className="public-deposit-modal__column">
              <section className="public-deposit-modal__section public-deposit-modal__breakdown">
                <h3><CalendarDays size={20} />Payment breakdown</h3>
                <div>
                  <strong>You pay today</strong>
                  <p><span>Stay charge</span><b>{request.display_reservation_payment}</b></p>
                  <p><span>Damage deposit (refundable)</span><b>{request.display_deposit}</b></p>
                  <p className="public-deposit-modal__total"><span>{paymentChoice === 'combined' ? 'Authorized today in two holds' : 'Processing today'}</span><b>{processingToday}</b></p>
                </div>
                <div>
                  <strong>What gets charged later</strong>
                  <p><span>Stay charge</span><b>{laterCharge}</b></p>
                  <small>{paymentChoice === 'combined' ? 'After checkout, MLADIS records the stay hold and refundable deposit separately.' : 'Charged closer to check-in.'}</small>
                </div>
                <div className="public-deposit-modal__grand-total">
                  <span>Total if paid together</span><b>{request.display_total}</b>
                </div>
              </section>
              <section className="public-deposit-modal__section">
                <h3><span>3</span>Select payment method</h3>
                <label className={`public-deposit-modal__method${provider === 'stripe' ? ' public-deposit-modal__method--selected' : ''}`}>
                  <input type="radio" name="payment_provider" value="stripe" checked={provider === 'stripe'} onChange={() => selectProvider('stripe')} />
                  <span className="public-deposit-modal__brand-stack"><i>VISA</i><i className="public-deposit-modal__mc">**</i></span>
                  <strong>Card / wallet through Stripe</strong>
                  <small><CheckCircle2 size={12} /> Secure <em>Fast</em></small>
                </label>
                <label className={`public-deposit-modal__method${provider === 'paypal' ? ' public-deposit-modal__method--selected' : ''}`}>
                  <input type="radio" name="payment_provider" value="paypal" checked={provider === 'paypal'} onChange={() => selectProvider('paypal')} />
                  <span className="public-deposit-modal__paypal">P</span>
                  <strong>PayPal</strong>
                  <small><CheckCircle2 size={12} /> Secure</small>
                </label>
                <p className="public-deposit-modal__secure-note"><ShieldCheck size={15} /> Your payment is encrypted and securely processed.</p>
              </section>
            </div>
          </div>
          {checkoutError && <p className="public-deposit-modal__error" role="alert">{checkoutError}</p>}
          <footer className="public-deposit-modal__actions">
            <button type="button" onClick={onClose}>Back</button>
            <button type="submit" disabled={isStartingCheckout || !allDocumentsAccepted}>
              <ShieldCheck size={17} /> {isStartingCheckout ? 'Opening checkout...' : 'Continue to secure payment'}
            </button>
          </footer>
        </form>
        <p className="public-deposit-modal__powered">Secure • Trusted • Powered by MLADIS & Stripe</p>
      </article>
    </div>
  );
}

function AgentRulesTabs({ stay, language }: { stay: PublicStay; language: Language }) {
  const t = copy[language];
  const cardPages = useMemo<AgentRuleTab[]>(() => [
    {
      id: 'arrival-prep',
      label: 'Arrival prep',
      cards: [
        { title: 'Ask before booking', description: 'Use the inquiry form for stay, dates, and fit questions.', icon: 'agent', tone: 'teal' },
        { title: 'Correct guest count', description: 'Guest count controls pricing and must match the reservation.', icon: 'guest', tone: 'orange' },
        { title: 'Host review', description: 'MLADIS reviews requests before confirming details.', icon: 'document', tone: 'blue' },
        { title: 'Check-in timing', description: 'Plan arrival around confirmed instructions and account updates.', icon: 'calendar', tone: 'violet' },
        { title: 'ID and account ready', description: 'Keep your account details current before the reservation is finalized.', icon: 'document', tone: 'green' },
        { title: 'Arrival questions', description: 'Ask for practical arrival support before travel day.', icon: 'agent', tone: 'teal' },
      ],
    },
    {
      id: 'local-guidance',
      label: 'Local guidance',
      cards: [
        { title: 'Area context', description: 'Residential Sol Oriens V sits in Santo Domingo Norte near key errands.', icon: 'area', tone: 'orange' },
        { title: 'Transport planning', description: 'Ask about arrival routes, rides, and nearby stops before booking.', icon: 'agent', tone: 'teal' },
        { title: 'Beach-day options', description: 'Juan Dolio and nearby beach trips can be planned around the stay.', icon: 'star', tone: 'blue' },
        { title: 'Practical local tips', description: 'Get help with groceries, restaurants, and timing for your group.', icon: 'document', tone: 'green' },
        { title: 'Errand planning', description: 'Coordinate malls, pharmacies, and food stops around check-in timing.', icon: 'area', tone: 'violet' },
        { title: 'Neighborhood rhythm', description: 'Keep arrival and late-night movement considerate for residents.', icon: 'shield', tone: 'teal' },
      ],
    },
    {
      id: 'house-rules',
      label: language === 'es' ? t.rules : 'House rules',
      cards: stay.rules.map((rule, index) => ({
        title: rule.title,
        description: rule.description,
        icon: index === 0 ? 'shield' : index === 1 ? 'payment' : index === 2 ? 'guest' : index === 3 ? 'calendar' : index === 4 ? 'document' : 'area',
        tone: index === 0 ? 'teal' : index === 1 ? 'blue' : index === 2 ? 'violet' : index === 3 ? 'green' : index === 4 ? 'orange' : 'teal',
      })),
    },
    {
      id: 'faqs',
      label: 'FAQs',
      cards: [
        { title: 'No inquiry payment', description: 'Sending an inquiry does not authorize a payment or deposit.', icon: 'payment', tone: 'blue' },
        { title: 'Terms before booking', description: 'MLADIS confirms the applicable deposit treatment and terms with the complete quote.', icon: 'shield', tone: 'teal' },
        { title: 'Host confirmation', description: 'An inquiry is not a confirmed reservation.', icon: 'document', tone: 'violet' },
        { title: 'Human support', description: 'Ask for practical help before the reservation is finalized.', icon: 'agent', tone: 'green' },
        { title: 'Cancellation windows', description: 'Review reservation dates and policy details before submitting.', icon: 'calendar', tone: 'orange' },
        { title: 'Messages stay saved', description: 'Important answers remain connected to the booking account.', icon: 'document', tone: 'blue' },
      ],
    },
  ], [language, stay.rules, t.rules]);
  const [cardPageIndex, setCardPageIndex] = useState(0);
  const activePage = cardPages[cardPageIndex] ?? cardPages[0];

  const moveCards = (direction: -1 | 1) => {
    setCardPageIndex((current) => (current + direction + cardPages.length) % cardPages.length);
  };

  const iconFor = (icon: AgentRuleIcon) => {
    if (icon === 'agent') return <Bot size={18} />;
    if (icon === 'area') return <MapPin size={18} />;
    if (icon === 'calendar') return <CalendarDays size={18} />;
    if (icon === 'document') return <ReceiptText size={18} />;
    if (icon === 'guest') return <Users size={18} />;
    if (icon === 'payment') return <CreditCard size={18} />;
    if (icon === 'star') return <Star size={18} />;
    return <ShieldCheck size={18} />;
  };

  return (
    <article className="agent-rules-tabs" aria-label="Booking agent guidance">
      <div className="agent-rules-tabs__tablist" aria-label="Booking guidance card groups">
        {cardPages.map((tab, index) => (
          <button
            type="button"
            className={`agent-rules-tabs__tab${index === cardPageIndex ? ' is-active' : ''}`}
            onClick={() => setCardPageIndex(index)}
            aria-controls="agent-rules-panel"
            aria-pressed={index === cardPageIndex}
            id={`agent-rules-tab-${tab.id}`}
            key={tab.id}
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div
        className="agent-rules-tabs__panel"
        id="agent-rules-panel"
        aria-labelledby={`agent-rules-tab-${activePage.id}`}
      >
        <div className="agent-rules-tabs__cards">
          {activePage.cards.length === 0 && <p>{language === 'es' ? 'Las reglas aún no están publicadas.' : 'House rules are not published yet.'}</p>}
          {(activePage.id === 'house-rules' ? activePage.cards : activePage.cards.slice(0, 4)).map((card) => (
            <article className={`agent-rules-tabs__card agent-rules-tabs__card--${card.tone}`} key={`${activePage.id}-${card.title}`}>
              <span>{iconFor(card.icon)}</span>
              <strong>{card.title}</strong>
              <p>{card.description}</p>
            </article>
          ))}
        </div>
      </div>
      <footer className="agent-rules-tabs__pager" aria-label="Booking guidance card pages">
        <button type="button" onClick={() => moveCards(-1)} aria-label="Previous booking guidance cards">
          <ChevronLeft size={17} />
        </button>
        <div>
          {cardPages.map((tab, index) => (
            <button
              type="button"
              className={index === cardPageIndex ? 'is-active' : ''}
              onClick={() => setCardPageIndex(index)}
              aria-label={`Show ${tab.label} cards`}
              key={`${tab.id}-dot`}
            />
          ))}
        </div>
        <button type="button" onClick={() => moveCards(1)} aria-label="Next booking guidance cards">
          <ChevronRight size={17} />
        </button>
      </footer>
    </article>
  );
}

function StayRulesList({ stay, language }: { stay: PublicStay; language: Language }) {
  if (!stay.rules.length) {
    return <p>{language === 'es' ? 'Las reglas aún no están publicadas.' : 'House rules are not published yet.'}</p>;
  }

  return (
    <ul className="public-stay-rules-list">
      {stay.rules.map((rule, index) => (
        <li key={`${rule.title}-${index}`}>
          <strong>{rule.title}</strong>
          <p>{rule.description}</p>
        </li>
      ))}
    </ul>
  );
}

function HomeAreaExperience({ snapshot, language }: { snapshot: PublicSiteSnapshot; language: Language }) {
  const t = copy[language];
  const tiles = useMemo(() => snapshot.areaTiles.slice(0, 4), [snapshot.areaTiles]);
  const { ordered: rotatedTiles } = useRotatingList(tiles, 5000);
  const zoomDistances = [22000, 30000, 40000, 52000, 66000, 82000];
  const [areaZoom, setAreaZoom] = useState(3);
  return (
    <section id="area" className="public-section public-home-v5-area">
      <div className="public-home-v5-area__copy">
        <h2>{t.areaTitle}</h2>
        <p>{t.areaText}</p>
        <div className="public-home-v5-area__cards">
          {rotatedTiles.map((tile) => (
            <article key={tile.title}>
              <img src={tile.imageUrl} alt={tile.title} />
              <h3>{tile.title}</h3>
              <p>{tile.caption}</p>
              <a href="#booking" onClick={handleBookingLinkClick} aria-label={`Ask about ${tile.title}`}>
                <ArrowUpRight size={15} />
              </a>
            </article>
          ))}
        </div>
      </div>
      <article className="public-home-v5-map-card public-home-v5-map-card--area">
        <div className="public-home-v5-map-card__header">
          <span><MapPin size={15} /> Santo Domingo Norte</span>
          <strong>Residential Sol Oriens V</strong>
          <a href={SOL_ORIENS_DIRECTIONS_URL} target="_blank" rel="noreferrer">Directions <ArrowUpRight size={14} /></a>
        </div>
        <iframe
          title="Residential Sol Oriens V area map"
          loading="lazy"
          allowFullScreen
          referrerPolicy="no-referrer-when-downgrade"
          src={mapEmbedWithDistance(zoomDistances[areaZoom])}
        />
        <div className="public-home-v5-map-zoom" aria-label="Map zoom controls">
          <button type="button" onClick={() => setAreaZoom(value => Math.max(0, value - 1))} aria-label="Zoom in">+</button>
          <button type="button" onClick={() => setAreaZoom(value => Math.min(zoomDistances.length - 1, value + 1))} aria-label="Zoom out">-</button>
        </div>
        <div className="public-home-v5-map-card__legend">
          <strong>Explore nearby</strong>
          <span><i className="public-home-v5-pin public-home-v5-pin--purple"><ShoppingBag size={13} /></i> Mall / Shopping</span>
          <span><i className="public-home-v5-pin public-home-v5-pin--orange"><Utensils size={13} /></i> Restaurant / Food</span>
          <span><i className="public-home-v5-pin public-home-v5-pin--blue"><Waves size={13} /></i> Beach</span>
          <span><i className="public-home-v5-pin public-home-v5-pin--green"><Music2 size={13} /></i> Entertainment</span>
          <a href={SOL_ORIENS_DIRECTIONS_URL} target="_blank" rel="noreferrer">View all places <ArrowUpRight size={14} /></a>
        </div>
      </article>
    </section>
  );
}

function HomeRulesSection({ stay, stays, language }: { stay: PublicStay; stays: PublicStay[]; language: Language }) {
  const t = copy[language];
  const spanish = language === 'es';
  const [page, setPage] = useState(1);
  const [playing, setPlaying] = useState(() => !window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const [hovered, setHovered] = useState(false);
  const ruleItems = stay.rules.map(rule => ({ title: rule.title, body: rule.description, icon: <FileText size={21} /> }));
  const careItems = [
    { title: spanish ? 'Limpieza' : 'Cleanliness', body: stay.ratingBreakdown.cleanliness ? `${stay.ratingBreakdown.cleanliness}/5 · Airbnb` : (spanish ? 'Consulta los detalles del alojamiento.' : 'Read the listing details.'), icon: <Sparkles size={21} /> },
    { title: spanish ? 'Comunicaci\u00f3n' : 'Communication', body: stay.ratingBreakdown.communication ? `${stay.ratingBreakdown.communication}/5 · Airbnb` : (spanish ? 'Pregunta al anfitri\u00f3n antes de reservar.' : 'Ask the host before booking.'), icon: <MessageSquareText size={21} /> },
    { title: spanish ? 'Valoraciones de hu\u00e9spedes' : 'Guest ratings', body: hasGuestRating(stay) ? `${stay.rating}/5 · ${stay.reviewCount} Airbnb reviews` : (spanish ? 'No hay valoraciones publicadas.' : 'No published rating available.'), icon: <Users size={21} /> },
  ];
  const bookingItems = [
    { title: spanish ? 'Solicitud sin pago' : 'Payment-free inquiry', body: spanish ? 'Enviar una solicitud no genera ning\u00fan cobro.' : 'No payment is collected when you send an inquiry.', icon: <ShieldCheck size={21} /> },
    { title: spanish ? 'Cotizaci\u00f3n revisada' : 'Reviewed quote', body: spanish ? 'Recibes los importes y las condiciones antes de pagar.' : 'Amounts and terms are confirmed before payment.', icon: <CreditCard size={21} /> },
    { title: spanish ? 'Registros de tu cuenta' : 'Account records', body: spanish ? 'Consulta tus solicitudes y actualizaciones desde tu cuenta.' : 'Review your requests and updates in your account.', icon: <ReceiptText size={21} /> },
  ];
  const arrivalItems = [
    { title: spanish ? 'Pregunta primero' : 'Ask before booking', body: spanish ? 'Consulta las reglas, fechas y necesidades de tu grupo.' : 'Ask about rules, dates and the needs of your group.', icon: <Bot size={21} /> },
    { title: spanish ? 'Cantidad de hu\u00e9spedes' : 'Correct guest count', body: spanish ? 'Indica la cantidad de personas en tu solicitud.' : 'Include the correct number of guests in your inquiry.', icon: <Users size={21} /> },
    { title: spanish ? 'Confirmaci\u00f3n del anfitri\u00f3n' : 'Host confirmation', body: spanish ? 'MLADIS revisa la disponibilidad antes de confirmar.' : 'MLADIS reviews availability before confirming.', icon: <CalendarDays size={21} /> },
  ];
  const pages = [
    [{ label: t.rules, tone: 'blue', items: ruleItems.slice(0, 3) }, { label: spanish ? 'Durante tu estad\u00eda' : 'During your stay', tone: 'teal', items: ruleItems.slice(3, 6) }],
    [{ label: spanish ? 'Cuidado del hu\u00e9sped' : 'Guest care', tone: 'blue', items: careItems }, { label: spanish ? 'Reserva segura' : 'Secure booking', tone: 'teal', items: bookingItems }],
    [{ label: spanish ? 'Antes de llegar' : 'Arrival prep', tone: 'blue', items: arrivalItems }, { label: spanish ? 'Antes de reservar' : 'Before booking', tone: 'teal', items: bookingItems }],
  ];
  useEffect(() => {
    if (!playing || hovered) return;
    const timer = window.setInterval(() => setPage(value => (value + 1) % 3), 15000);
    return () => window.clearInterval(timer);
  }, [playing, hovered]);
  const groups = pages[page];
  return (
    <section id="rules" className="public-section public-home-v5-rules-map" aria-labelledby="public-rules-title">
      <div className="public-home-v5-rules-copy">
        <p className="public-home-v5-rules-alert"><ShieldCheck size={18} aria-hidden="true" /> {spanish ? 'Promesa de confianza de MLADIS' : 'MLADIS trust promise'}</p>
        <h2 id="public-rules-title">{spanish ? 'Conoce dónde te hospedarás' : 'Know where you’re staying'}</h2>
        <p>{spanish ? 'Información clara sobre nuestros alojamientos en Santo Domingo Norte y las reglas de cada uno.' : 'Clear stay information for Santo Domingo Norte, with house rules you can read before booking.'}</p>
        <div className="public-home-v5-rules-promise" aria-label={spanish ? 'Antes de reservar' : 'Before booking'}>
          <span><CalendarDays size={17} aria-hidden="true" /> {spanish ? 'Revisión de fechas' : 'Date check'}</span>
          <span><FileText size={17} aria-hidden="true" /> {spanish ? 'Cotización completa' : 'Complete quote'}</span>
          <span><Bot size={17} aria-hidden="true" /> {spanish ? 'Confirmación del anfitrión' : 'Host confirmation'}</span>
        </div>
        <article className="public-home-v5-trust-card" aria-label="MLADIS trust details" onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)} onFocus={event => { if (event.target.matches(':focus-visible')) setPlaying(false); }}>
          <div className="public-home-v5-trust-card__tabs">
            {groups.map((group, index) => <span className={`public-home-v5-trust-card__tab public-home-v5-trust-card__tab--${group.tone}${index === 0 ? ' is-active' : ''}`} key={group.label}>{index === 0 ? <Users size={19} /> : <ShieldCheck size={19} />}{group.label}</span>)}
          </div>
          <div className="public-home-v5-trust-card__grid" aria-live={playing ? 'off' : 'polite'}>
            {groups.map(group => <div className="public-home-v5-trust-card__column" key={group.label}>
              {group.items.length === 0 && <p>{spanish ? 'No hay reglas adicionales publicadas.' : 'No additional rules published.'}</p>}
              {group.items.map(item => <article className={`public-home-v5-trust-card__item public-home-v5-trust-card__item--${group.tone}`} key={item.title}><span>{item.icon}</span><div><strong>{item.title}</strong><p>{item.body}</p></div></article>)}
            </div>)}
          </div>
          <footer className="public-home-v5-trust-card__pager" aria-label="Trust promise rotation">
            <button type="button" onClick={() => { setPlaying(false); setPage(value => (value + 2) % 3); }} aria-label="Previous trust page"><ChevronLeft size={16} /></button>
            {pages.map((_, index) => <button type="button" className={page === index ? 'is-active' : ''} aria-label={`Trust page ${index + 1}`} aria-current={page === index ? 'true' : undefined} onClick={() => { setPlaying(false); setPage(index); }} key={index}>{index + 1}</button>)}
            <button type="button" onClick={() => { setPlaying(false); setPage(value => (value + 1) % 3); }} aria-label="Next trust page"><ChevronRight size={16} /></button>
            <button type="button" className="public-trust-toggle" aria-label={playing ? 'Pause trust rotation' : 'Resume trust rotation'} onClick={() => setPlaying(value => !value)}>{playing ? <Pause size={15} /> : <Play size={15} />}<small>15s</small></button>
          </footer>
        </article>
        <details className="public-restored-rules-details">
          <summary>{t.rules}: {formatStayName(stay.name)}</summary>
          <StayRulesList stay={stay} language={language} />
          <ul className="public-stay-rules-links">{stays.map(item => <li key={item.id}><a href={`${item.detailUrl}#rules`}>{t.rules}: {formatStayName(item.name)}</a></li>)}</ul>
        </details>
      </div>
      <article className="public-home-v5-map-card public-home-v5-map-card--large">
        <div className="public-home-v5-map-card__header"><span><MapPin size={15} /> Sol Oriens V stay area</span><strong>Residential Sol Oriens V, Santo Domingo Norte, Dominican Republic</strong><a className="public-home-v5-map-card__button" href={SOL_ORIENS_DIRECTIONS_URL} target="_blank" rel="noreferrer">View full map <ArrowUpRight size={14} /></a></div>
        <iframe title="Sol Oriens V apartment location map" loading="lazy" allowFullScreen referrerPolicy="no-referrer-when-downgrade" src={mapEmbedWithDistance(7600)} />
        <div className="public-home-v5-stay-markers" aria-label="Explore the stays in this residential area">
          {stays.slice(0, 3).map((item, index) => <StayCard stay={item} language={language} variant="map" index={index} key={item.id} />)}
        </div>
      </article>
    </section>
  );
}

function HomeTrustStrip({ snapshot, language }: { snapshot: PublicSiteSnapshot; language: Language }) {
  const stay = snapshot.homepageFeaturedStay;
  const spanish = language === 'es';
  return (
    <section className="public-home-v5-trust-strip" aria-label={spanish ? 'Antes de reservar' : 'Before booking'}>
      <article><ShieldCheck size={22} /><strong>{spanish ? 'Valoraciones de hu\u00e9spedes' : 'Trusted by guests'}</strong><span>{stay && hasGuestRating(stay) ? `${stay.rating}/5 · ${stay.reviewCount} Airbnb reviews · ${formatStayName(stay.name)}` : (spanish ? 'Consulta los detalles de cada alojamiento.' : 'Read each listing for its own details.')}</span></article>
      <article><CreditCard size={22} /><strong>{spanish ? 'Reserva segura' : 'Secure booking'}</strong><span>{spanish ? 'Enviar una solicitud no genera ning\u00fan cobro.' : 'No payment is collected with an inquiry.'}</span></article>
      <article><Bot size={22} /><strong>{spanish ? 'Apoyo del anfitri\u00f3n' : 'Human support'}</strong><span>{spanish ? 'Consulta tus preguntas con MLADIS antes de reservar.' : 'Ask MLADIS your questions before booking.'}</span></article>
    </section>
  );
}

function HomeExperience({ snapshot, userContext, language }: { snapshot: PublicSiteSnapshot; userContext: PublicUserContext; language: Language }) {
  const t = copy[language];
  const heroStay = snapshot.homepageFeaturedStay;
  const heroStats = [
    { label: 'Stay options', value: String(snapshot.stays.length), icon: <Home size={18} />, tone: 'green' },
    { label: 'Guest rating', value: heroStay && hasGuestRating(heroStay) ? heroStay.rating : 'Not rated', icon: <Star size={18} />, tone: 'blue' },
    { label: 'Deposit policy', value: snapshot.depositPolicyLabel || 'In your quote', icon: <CreditCard size={18} />, tone: 'orange' },
    { label: 'Agent limit', value: userContext.agent.questionLimit > 0 ? `${userContext.agent.questionLimit}/user` : 'No limit', icon: <Bot size={18} />, tone: 'indigo' },
  ];

  return (
    <>
      <section className="public-hero public-hero--v4 public-home-v5-hero">
        <div className="public-hero__copy">
          <h1>{t.heroTitle}</h1>
          <p>{t.heroText}</p>
          <div className="public-hero__actions">
            <a href="#booking" onClick={handleBookingLinkClick}>{t.primary} <ArrowUpRight size={17} /></a>
            <a href="#stays">{t.secondary}</a>
          </div>
        </div>
        {heroStay && <StayCard stay={heroStay} language={language} variant="hero" snapshot={snapshot} userContext={userContext} />}
      </section>

      <section className="public-home-metrics public-home-metrics--strip" aria-label="Stay highlights">
        {heroStats.map((stat) => (
          <article className={`public-home-metric public-home-metric--${stat.tone}`} key={stat.label}>
            <span>{stat.icon}</span>
            <strong>{stat.value}</strong>
            <small>{stat.label}</small>
          </article>
        ))}
        <HomeLovedGuestsCard stays={snapshot.stays} language={language} />
      </section>

      <section id="stays" className="public-section public-home-v5-stays">
        <div className="public-section__heading">
          <h2>{t.staysTitle}</h2>
          <p>{t.staysText}</p>
        </div>
        <HomeStayGrid stays={snapshot.homepageComparisonStays} language={language} />
      </section>

      {heroStay && <HomeRulesSection stay={heroStay} stays={snapshot.stays} language={language} />}

      <HomeTrustStrip snapshot={snapshot} language={language} />

      <AgentBookingSection snapshot={snapshot} userContext={userContext} stay={heroStay} language={language} guestRatings="home" />

      <HomeAreaExperience snapshot={snapshot} language={language} />

      <MissionSection snapshot={snapshot} language={language} />
    </>
  );
}

function AreaSection({ snapshot, language }: { snapshot: PublicSiteSnapshot; language: Language }) {
  const t = copy[language];
  return (
    <section id="area" className="public-section public-area">
      <div className="public-section__heading">
        <h2>{t.areaTitle}</h2>
        <p>{t.areaText}</p>
      </div>
      <div className="public-area-grid">
        {snapshot.areaTiles.map((tile) => (
          <article key={tile.title}>
            <img src={tile.imageUrl} alt={tile.title} />
            <div>
              <h3>{tile.title}</h3>
              <p>{tile.caption}</p>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

function MissionSection({ snapshot, language }: { snapshot: PublicSiteSnapshot; language: Language }) {
  const t = copy[language];
  return (
    <section className="public-section public-mission">
      <h2>{t.mission}</h2>
      <div>
        {snapshot.missionCauses.slice(0, 3).map((cause) => (
          <article key={cause.title}>
            <HeartHandshake size={20} />
            <strong>{cause.title}</strong>
            <p>{cause.description}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

function StayDetailExperience({ snapshot, userContext, stay, language }: { snapshot: PublicSiteSnapshot; userContext: PublicUserContext; stay: PublicStay; language: Language }) {
  const t = copy[language];
  const gallery = stay.gallery.length ? stay.gallery : [{ imageUrl: stay.imageUrl, altText: stay.name, caption: stay.name }];
  return (
    <>
      <section className="public-subhero public-stay-detail-hero">
        <div>
          <a className="public-subtle-link" href="/#stays">All stays</a>
          <h1>{stay.name}</h1>
          <StayGuestRating stay={stay} language={language} />
          <p>{stay.description}</p>
          <div className="public-proof-strip">
            <span><MapPin size={16} /> {stay.location}</span>
            {stay.statList.slice(0, 4).map((stat) => <span key={stat}>{stat}</span>)}
            <span><ShieldCheck size={16} /> No payment with inquiry</span>
          </div>
          <div className="public-hero__actions">
            <a href="#booking" onClick={handleBookingLinkClick}>{t.primary} <ArrowUpRight size={17} /></a>
            <a href={stay.airbnbUrl} target="_blank" rel="noreferrer">View on Airbnb</a>
          </div>
        </div>
        <img src={stay.imageUrl} alt={stay.name} />
      </section>

      <section className="public-section public-gallery-section">
        <div className="public-section__heading">
          <h2>{t.gallery}</h2>
          <p>Apartment photos</p>
        </div>
        <div className="public-feature-gallery">
          {gallery.slice(0, 8).map((image) => (
            <figure key={image.imageUrl}>
              <img src={image.imageUrl} alt={image.altText} />
              <figcaption>{image.caption || image.altText}</figcaption>
            </figure>
          ))}
        </div>
      </section>

      <StayRatingBreakdown stay={stay} language={language} />

      {stay.highlights.length > 0 && <section className="public-section public-feature-shell">
        <div className="public-two-col">
          <article>
            <h3>{t.highlights}</h3>
            {stay.highlights.slice(0, 4).map((highlight) => (
              <p key={highlight.title}><Sparkles size={15} /> <strong>{highlight.title}</strong> {highlight.body}</p>
            ))}
          </article>
        </div>
      </section>}

      <section id="rules" className="public-section public-stay-rules" aria-labelledby="public-rules-title">
        <h2 id="public-rules-title">{t.rules}</h2>
        <StayRulesList stay={stay} language={language} />
      </section>

      <AgentBookingSection snapshot={snapshot} userContext={userContext} stay={stay} language={language} guestRatings="stay" />
    </>
  );
}

function AboutExperience({ snapshot, userContext, language }: { snapshot: PublicSiteSnapshot; userContext: PublicUserContext; language: Language }) {
  const t = copy[language];
  return (
    <>
      <section className="public-subhero public-about-hero">
        <div>
          <h1>{t.aboutTitle}</h1>
          <p>{t.aboutText}</p>
          <div className="public-proof-strip">
            <span><MapPin size={16} /> {snapshot.publicAddressLabel}</span>
            <span><Star size={16} /> Guest-led hospitality</span>
            <span><HeartHandshake size={16} /> Mission support</span>
          </div>
        </div>
      </section>
      <AreaSection snapshot={snapshot} language={language} />
      <section className="public-section public-feature-shell">
        <div className="public-section__heading">
          <h2>Why guests book with us</h2>
          <p>{t.aboutMission}</p>
        </div>
        <div className="public-stay-grid">
          {snapshot.stays.map((stay) => <StayCard stay={stay} language={language} key={stay.id} />)}
        </div>
      </section>
      <MissionSection snapshot={snapshot} language={language} />
      <AgentBookingSection snapshot={snapshot} userContext={userContext} stay={snapshot.stays[0]} language={language} />
    </>
  );
}

function LegalExperience({ snapshot, kind }: { snapshot: PublicSiteSnapshot; kind: LegalKind }) {
  const titles = {
    business: 'Business profile',
    privacy: 'Privacy policy',
    terms: 'Terms of service',
    'data-deletion': 'Data deletion instructions',
  };
  const intro = {
    business: `MLADIS operates hosted stays from ${snapshot.publicAddressLabel}. Contact ${snapshot.contactEmail} for business, privacy, or booking questions.`,
    privacy: `We collect booking and account details needed to manage reservations, deposits, invoices, customer support, and optional promotions. Contact ${snapshot.contactEmail} for privacy requests.`,
    terms: 'Reservations are admin-confirmed, deposits are processed through configured payment providers, and house rules apply to each stay.',
    'data-deletion': `To request deletion of account or social login data, email ${snapshot.contactEmail} with the account email and provider used to sign in.`,
  };
  return (
    <section className="public-section public-legal">
      <div className="public-subhero">
        <div>
          <a className="public-subtle-link" href="/">Back to MLADIS</a>
          <h1>{titles[kind]}</h1>
          <p>{intro[kind]}</p>
        </div>
      </div>
      <div className="public-legal-grid">
        <article>
          <FileText size={22} />
          <h3>What this covers</h3>
          <p>{intro[kind]}</p>
        </article>
        <article>
          <ShieldCheck size={22} />
          <h3>Guest protection</h3>
          <p>We keep operational details private, use secure payment flows, and keep booking records tied to the guest account where possible.</p>
        </article>
        <article>
          <MessageSquareText size={22} />
          <h3>Contact</h3>
          <p>{snapshot.contactEmail}</p>
        </article>
      </div>
    </section>
  );
}

type AccountIconKey = 'guest' | 'calendar' | 'invoice' | 'home' | 'dashboard' | 'reservations' | 'reports' | 'customers' | 'deposits' | 'agent' | 'tools';

class AccountStatCardModel {
  constructor(
    public readonly label: string,
    public readonly value: string,
    public readonly caption: string,
    public readonly icon: AccountIconKey,
    public readonly tone: 'teal' | 'blue' | 'violet' | 'green',
  ) {}
}

class AccountAdminToolModel {
  constructor(
    public readonly label: string,
    public readonly href: string,
    public readonly detail: string,
    public readonly icon: AccountIconKey,
    public readonly tone: 'cyan' | 'blue' | 'violet' | 'green' | 'amber' | 'teal' | 'indigo' | 'rose',
  ) {}
}

class AccountTimelineStepModel {
  constructor(
    public readonly label: string,
    public readonly value: string,
    public readonly status: 'done' | 'current' | 'future',
  ) {}
}

function accountIcon(icon: AccountIconKey, size = 20) {
  if (icon === 'guest' || icon === 'customers') return <Users size={size} />;
  if (icon === 'calendar') return <CalendarDays size={size} />;
  if (icon === 'invoice' || icon === 'reports') return <FileText size={size} />;
  if (icon === 'home' || icon === 'dashboard') return <Home size={size} />;
  if (icon === 'reservations') return <ReceiptText size={size} />;
  if (icon === 'deposits') return <CreditCard size={size} />;
  if (icon === 'agent') return <Bot size={size} />;
  return <ShieldCheck size={size} />;
}

function compactStatusTone(status: AccountReservation['statusCode']) {
  if (status === 'confirmed') return 'confirmed';
  if (status === 'canceled' || status === 'declined') return 'cancelled';
  return 'pending';
}

function accountDepositStep(status: AccountReservation['depositStatusCode']) {
  switch (status) {
    case null: return new AccountTimelineStepModel('Deposit', 'No deposit on record', 'future');
    case 'new': return new AccountTimelineStepModel('Deposit', 'Not authorized', 'future');
    case 'requires_configuration': return new AccountTimelineStepModel('Deposit', 'Checkout unavailable', 'future');
    case 'checkout_created': return new AccountTimelineStepModel('Deposit', 'Checkout pending', 'current');
    case 'requires_capture': return new AccountTimelineStepModel('Deposit', 'Hold authorized', 'done');
    case 'captured': return new AccountTimelineStepModel('Deposit', 'Captured, not held', 'done');
    case 'canceled': return new AccountTimelineStepModel('Deposit', 'Canceled, no hold', 'future');
    case 'failed': return new AccountTimelineStepModel('Deposit', 'Checkout failed', 'future');
    default: return new AccountTimelineStepModel('Deposit', 'Status unavailable', 'future');
  }
}

function stayForReservation(snapshot: PublicSiteSnapshot, reservation: AccountReservation | null) {
  return snapshot.stays.find((stay) => stay.id === reservation?.itemId) ?? null;
}

function accountDateRange(reservation: AccountReservation) {
  if (!reservation.checkIn || !reservation.checkOut) return 'Dates pending';
  return `${formatDate(reservation.checkIn)} – ${formatDate(reservation.checkOut)}`;
}

function activeStayCount(reservations: AccountReservation[]) {
  const now = new Date();
  return reservations.filter((reservation) => {
    const starts = reservation.checkIn ? new Date(`${reservation.checkIn}T00:00:00`) : null;
    const ends = reservation.checkOut ? new Date(`${reservation.checkOut}T23:59:59`) : null;
    return reservation.statusCode === 'confirmed' && starts && ends && starts <= now && ends >= now;
  }).length;
}

function AccountStatCard({ stat }: { stat: AccountStatCardModel }) {
  return (
    <article className={`account-v2-stat account-v2-stat--${stat.tone}`}>
      <span>{accountIcon(stat.icon, 23)}</span>
      <div>
        <small>{stat.label}</small>
        <strong>{stat.value}</strong>
        <em>{stat.caption}</em>
      </div>
    </article>
  );
}

function AccountExperience({ snapshot, userContext, language }: { snapshot: PublicSiteSnapshot; userContext: PublicUserContext; language: Language }) {
  const t = copy[language];
  const service = useMemo(() => AccountFactory.create(), []);
  const [load, setLoad] = useState<
    { phase: 'loading' | 'failed' } | { phase: 'ready'; account: AccountSnapshot }
  >({ phase: 'loading' });
  const [attempt, setAttempt] = useState(0);
  const retryPending = useRef(false);
  const retryButton = useRef<HTMLButtonElement>(null);
  const loadStatus = useRef<HTMLParagraphElement>(null);
  const accountHeading = useRef<HTMLHeadingElement>(null);
  const reservationCenter = useRef<HTMLElement>(null);
  const unavailableHeading = useRef<HTMLHeadingElement>(null);
  const match = currentPath().match(/^\/accounts\/reservations\/(\d+)\/?(edit|cancel)?\/?$/);
  const token = csrfToken();

  useEffect(() => {
    let active = true;
    async function loadReservations() {
      // Skip a discarded effect before starting the request.
      await Promise.resolve();
      if (!active) return;
      try {
        const account = await service.loadAccount();
        if (active) setLoad({ phase: 'ready', account });
      } catch {
        if (active) setLoad({ phase: 'failed' });
      }
    }
    void loadReservations();
    return () => {
      active = false;
    };
  }, [service, attempt]);

  useEffect(() => {
    if (attempt === 0) return;
    if (load.phase === 'loading') {
      loadStatus.current?.focus();
      return;
    }
    retryPending.current = false;
    if (load.phase === 'failed') {
      retryButton.current?.focus();
    } else if (unavailableHeading.current) {
      unavailableHeading.current.focus();
    } else if (reservationCenter.current && currentPath().startsWith('/accounts/reservations/')) {
      // A rejected edit already focuses its own validation summary.
      if (!document.getElementById('mladis-reservation-edit-state')) reservationCenter.current?.focus();
    } else {
      accountHeading.current?.focus();
    }
  }, [load.phase, attempt]);

  function retry() {
    if (load.phase !== 'failed' || retryPending.current) return;
    retryPending.current = true;
    setLoad({ phase: 'loading' });
    setAttempt((current) => current + 1);
  }

  if (load.phase !== 'ready') {
    const loading = load.phase === 'loading';
    return (
      <section className="public-section account-load-state" aria-label={t.accountTitle}>
        {loading ? (
          <p ref={loadStatus} role="status" tabIndex={-1}>
            {language === 'es' ? 'Cargando tus reservas…' : 'Loading your reservations…'}
          </p>
        ) : (
          <>
            <p role="alert">
              {language === 'es' ? 'No pudimos cargar tus reservas.' : "We couldn't load your reservations."}
            </p>
            <button ref={retryButton} type="button" className="account-v2-history-toggle" onClick={retry}>
              {language === 'es' ? 'Volver a intentar' : 'Try again'}
            </button>
          </>
        )}
      </section>
    );
  }

  const { account } = load;
  const activeReservation = match
    ? account.reservations.find((reservation) => reservation.id === Number(match[1])) ?? null
    : null;
  const mode = match?.[2] ?? 'detail';
  const reservationUnavailable = Boolean(match && !activeReservation);
  const selectedReservation = match ? activeReservation : account.reservations[0] ?? null;
  const selectedStay = stayForReservation(snapshot, selectedReservation);
  const requestDefaultStay = reservationUnavailable ? null
    : selectedReservation ? selectedStay : snapshot.stays[0] ?? null;
  const invoiceTotal = account.invoices.length;
  const stats = [
    new AccountStatCardModel('Guest', account.name || userContext.displayName || 'Guest account', account.email || userContext.email || 'Signed-in account', 'guest', 'teal'),
    new AccountStatCardModel('Total reservations', String(account.reservations.length), 'Upcoming & past', 'calendar', 'blue'),
    new AccountStatCardModel('Invoices', String(invoiceTotal), invoiceTotal === 1 ? '1 total outstanding' : 'Total outstanding', 'invoice', 'violet'),
    new AccountStatCardModel('Active stays', String(activeStayCount(account.reservations)), 'Currently active', 'home', 'green'),
  ];

  return (
    <div className="account-v2-page">
      <section className="account-v2-hero">
        <div>
          <h1 ref={accountHeading} tabIndex={-1}>{t.accountTitle}</h1>
          <p>{t.accountText}</p>
        </div>
        {requestDefaultStay && (
          <figure>
            <img src={requestDefaultStay.imageUrl} alt={formatStayName(requestDefaultStay.name)} />
          </figure>
        )}
      </section>

      <section className="account-v2-stats" aria-label="Account summary">
        {stats.map((stat) => <AccountStatCard stat={stat} key={stat.label} />)}
      </section>

      {!userContext.emailVerified && <section className="public-section" role="status">
        <p>{language === 'es'
          ? 'Confirma tu correo para vincular reservas anteriores de forma segura.'
          : 'Verify your email to securely connect any previous reservations.'}</p>
        <a href="/oauth/email/" className="public-secondary">{language === 'es' ? 'Verificar correo' : 'Verify email'}</a>
      </section>}

      {account.isStaff && <AccountAdminTools />}

      <section className="public-section account-v2-workspace">
        <AccountReservationList
          reservations={account.reservations}
          selectedId={selectedReservation?.id}
          snapshot={snapshot}
        />

        <article ref={reservationCenter} className="account-v2-center" tabIndex={-1}>
          {reservationUnavailable ? (
            <div className="account-v2-empty account-reservation-unavailable">
              <h2 ref={unavailableHeading} tabIndex={-1}>
                {language === 'es' ? 'Esta reserva no está disponible.' : 'This reservation is unavailable.'}
              </h2>
              <a href="/accounts/">{language === 'es' ? 'Volver a mis reservas' : 'Return to reservations'}</a>
            </div>
          ) : mode === 'edit' && activeReservation ? (
            <ReservationEditForm reservation={activeReservation} token={token} />
          ) : mode === 'cancel' && activeReservation ? (
            <ReservationCancelForm reservation={activeReservation} token={token} />
          ) : selectedReservation ? (
            <>
              <ReservationEditFeedback />
              <ReservationCancelFeedback />
              <AccountReservationCenter
                reservation={selectedReservation}
                stay={selectedStay}
                contactUrl={snapshot.reservationContactUrl(selectedReservation.requestKey)}
                invoices={account.invoices}
                transactionDocuments={account.transactionDocuments}
              />
            </>
          ) : (
            <div className="account-v2-empty">
              <h2>Reservation center</h2>
              <p>Select a reservation to see details, edit eligible requests, or cancel when the current policy allows it.</p>
            </div>
          )}
        </article>
      </section>

      <div className="account-v2-booking-anchor">
        <AgentBookingSection snapshot={snapshot} userContext={userContext} stay={requestDefaultStay} language={language} />
      </div>
    </div>
  );
}

function AccountAdminTools() {
  const tools = [
    new AccountAdminToolModel('Operations dashboard', '/ops/dashboard/', 'Metrics, deposits, agent questions, and stay performance.', 'dashboard', 'cyan'),
    new AccountAdminToolModel('Reservations CRM', '/ops/reservations/', 'Combined direct requests and imported Airbnb guest records.', 'reservations', 'blue'),
    new AccountAdminToolModel('Reports', '/ops/reports/', 'Operational charts for visits, bookings, deposits, feedback, and agent questions.', 'reports', 'violet'),
    new AccountAdminToolModel('Customers', '/ops/customers/', 'Guest profiles, segments, consent, feedback, and promotion readiness.', 'customers', 'green'),
    new AccountAdminToolModel('Deposits', '/ops/deposits/', 'Stripe and PayPal security deposit records in a managed ledger.', 'deposits', 'amber'),
    new AccountAdminToolModel('Agent workspace', '/ops/agent/', 'Question analytics and FAQ training controls.', 'agent', 'teal'),
    new AccountAdminToolModel('Business calendar', '/ops/calendar/', 'Block dates, pricing overrides, and availability review.', 'calendar', 'indigo'),
    new AccountAdminToolModel('Admin tools', '/admin/', 'Full protected admin tools.', 'tools', 'rose'),
  ];
  return (
    <section className="account-v2-admin-tools">
      <div className="account-v2-admin-tools__header">
        <span><ShieldCheck size={22} /> Admin command center</span>
        <strong>Staff access enabled <CheckCircle2 size={15} /></strong>
        <p>You are signed in with staff access, so the operational tools are available in this account.</p>
      </div>
      <div className="account-v2-admin-grid">
        {tools.map((tool) => (
          <a className={`account-v2-admin-card account-v2-admin-card--${tool.tone}`} href={tool.href} key={tool.label}>
            {accountIcon(tool.icon, 27)}
            <span>
              <strong>{tool.label}</strong>
              <small>{tool.detail}</small>
            </span>
            <ArrowUpRight size={20} />
          </a>
        ))}
      </div>
    </section>
  );
}

const COMPACT_RESERVATION_COUNT = 4;

function AccountReservationList({
  reservations,
  selectedId,
  snapshot,
}: {
  reservations: AccountReservation[];
  selectedId?: number;
  snapshot: PublicSiteSnapshot;
}) {
  const [expanded, setExpanded] = useState(false);
  const visible = expanded ? reservations : reservations.filter(
    (reservation, index) => index < COMPACT_RESERVATION_COUNT || reservation.id === selectedId,
  );
  return (
    <article className="account-v2-list">
      <header>
        <h2>Reservations</h2>
        <a href="#booking" onClick={handleBookingLinkClick}>+ New request</a>
      </header>
      {reservations.length === 0 ? (
        <p>No reservations yet. Start a stay request when you are ready.</p>
      ) : (
        <>
          <p className="account-v2-history-count" aria-live="polite">{visible.length} of {reservations.length} reservations</p>
          {reservations.length > COMPACT_RESERVATION_COUNT && (expanded || visible.length < reservations.length) && (
            <button className="account-v2-history-toggle" type="button" aria-expanded={expanded}
              aria-controls="account-reservation-history" onClick={() => setExpanded(!expanded)}>
              <CalendarDays size={16} aria-hidden="true" />
              {expanded ? 'Show fewer reservations' : 'Show all reservations'}
              <ChevronDown size={16} aria-hidden="true" />
            </button>
          )}
          <div className="account-v2-reservation-stack" id="account-reservation-history">
            {visible.map((reservation) => (
              <AccountReservationRow
                key={reservation.id}
                reservation={reservation}
                stay={stayForReservation(snapshot, reservation)}
                selected={selectedId === reservation.id}
              />
            ))}
          </div>
        </>
      )}
    </article>
  );
}

function AccountReservationRow({
  reservation,
  stay,
  selected,
}: {
  reservation: AccountReservation;
  stay: PublicStay | null;
  selected: boolean;
}) {
  return (
    <a className={`account-v2-row${selected ? ' is-selected' : ''}`} href={reservation.detailUrl}
      aria-current={selected ? 'true' : undefined}>
      {stay && <img src={stay.imageUrl} alt="" loading="lazy" />}
      <span>
        <strong>{formatStayName(reservation.stayName)}</strong>
        <small>{accountDateRange(reservation)}</small>
        <small>{reservation.guests} guests</small>
      </span>
      <em className={`account-v2-status account-v2-status--${compactStatusTone(reservation.statusCode)}`}>{reservation.status}</em>
      <ChevronRight size={17} />
    </a>
  );
}

function AccountReservationCenter({
  reservation,
  stay,
  contactUrl,
  invoices,
  transactionDocuments,
}: {
  reservation: AccountReservation;
  stay: PublicStay | null;
  contactUrl: string | null;
  invoices: AccountSnapshot['invoices'];
  transactionDocuments: AccountSnapshot['transactionDocuments'];
}) {
  const nights = nightsBetween(reservation.checkIn, reservation.checkOut);
  const confirmed = reservation.statusCode === 'confirmed';
  const closed = reservation.statusCode === 'canceled' || reservation.statusCode === 'declined';
  const deposit = accountDepositStep(reservation.depositStatusCode);
  const timeline = [
    new AccountTimelineStepModel('Request received', reservation.createdAt ? formatDate(reservation.createdAt.slice(0, 10)) : 'Saved', 'done'),
    new AccountTimelineStepModel('Booking status', reservation.status, confirmed ? 'done' : closed ? 'future' : 'current'),
    deposit,
  ];
  if (!closed) {
    const prefix = confirmed ? '' : 'Requested ';
    timeline.push(
      new AccountTimelineStepModel(`${prefix}Check-in`, formatDate(reservation.checkIn), 'future'),
      new AccountTimelineStepModel(`${prefix}Check-out`, formatDate(reservation.checkOut), 'future'),
    );
  }
  const reservationInvoices = invoices.filter((invoice) => invoice.reservationId === reservation.id);
  const reservationDocuments = transactionDocuments.filter((document) => document.reservationId === reservation.id);
  const latestInvoice = reservationInvoices[0] ?? null;

  return (
    <>
      <header className="account-v2-center__header">
        {stay && <img src={stay.imageUrl} alt={formatStayName(stay.name)} />}
        <div>
          <h2>{formatStayName(reservation.stayName)}</h2>
          <span>Reference: {reservation.requestKey}</span>
          <p>{accountDateRange(reservation)} <b>•</b> {nights} night{nights === 1 ? '' : 's'} <b>•</b> {reservation.guests} guests</p>
        </div>
        <em className={`account-v2-status account-v2-status--${compactStatusTone(reservation.statusCode)}`}>{reservation.status}</em>
      </header>

      <div className="account-v2-center__badges">
        <span><ShieldCheck size={20} /><strong>Deposit status</strong><small>{deposit.value}</small></span>
        <span><FileText size={20} /><strong>Invoice status</strong><small>{latestInvoice ? latestInvoice.status : 'No invoices'}</small></span>
        <span><Clock size={20} /><strong>Cancellation window</strong><small>{reservation.canCancel ? 'Host review' : 'Contact host'}</small></span>
      </div>

      <div className="account-v2-center__split">
        <section className="account-v2-payment-card">
          <h3>Request amounts</h3>
          <p><span>Request subtotal</span><strong>{reservation.displaySubtotal}</strong></p>
          {reservation.displayDiscount && <p><span>Discount</span><strong>{reservation.displayDiscount}</strong></p>}
          <p><span>Stay amount</span><strong>{reservation.displayReservationPayment}</strong></p>
          <p><span>Deposit amount</span><strong>{reservation.displayDeposit}</strong></p>
          <p className="account-v2-payment-card__total"><span>Request total</span><strong>{reservation.displayTotal}</strong></p>
          <small>Request amounts do not indicate a charge or hold.</small>
        </section>

        <section className="account-v2-next-card">
          <h3>Reservation progress</h3>
          {timeline.map((step) => (
            <p className={`account-v2-step account-v2-step--${step.status}`} key={step.label}>
              <i />
              <span>{step.label}</span>
              <strong>{step.value}</strong>
            </p>
          ))}
        </section>
      </div>

      <section className="account-v2-documents" aria-label="Documents and receipts">
        <header>
          <h3><ReceiptText size={17} /> Documents &amp; receipts</h3>
          <p>View available invoices and payment records.</p>
        </header>
        {reservationDocuments.length > 0 ? (
          <div>
            {reservationDocuments.map((document) => (
              <article key={document.id}>
                <FileText size={18} />
                <span>
                  <strong>{document.title}</strong>
                  <small>{document.reference} · {document.status} · {document.displayAmount}</small>
                </span>
                <a href={document.viewUrl} target="_blank" rel="noreferrer">View</a>
                {document.downloadUrl && <a href={document.downloadUrl}>Download</a>}
              </article>
            ))}
          </div>
        ) : (
          <p className="account-v2-documents__empty">Transaction documents will appear here after payment authorization or invoice creation.</p>
        )}
      </section>

      <footer className="account-v2-center__actions">
        {reservation.reviewedQuoteUrl && <a href={reservation.reviewedQuoteUrl}><FileText size={16} /> Review quote</a>}
        <a href={reservation.detailUrl}><ReceiptText size={16} /> View details</a>
        {reservation.canEdit && <a href={reservation.editUrl}><PencilLine size={16} /> Edit request</a>}
        {reservation.canCancel && <a href={reservation.cancelUrl}><X size={16} /> Cancel request</a>}
        {contactUrl
          ? <a href={contactUrl}><MessageSquareText size={16} aria-hidden="true" /> Message host</a>
          : <span className="account-v2-contact-unavailable">Host email unavailable</span>}
        {reservation.airbnbUrl && <a href={reservation.airbnbUrl} target="_blank" rel="noreferrer"><ArrowUpRight size={16} /> Airbnb</a>}
      </footer>
    </>
  );
}

type ReservationEditField = 'phone' | 'check_in' | 'check_out' | 'guests' | 'message';

interface ReservationEditState {
  values: Partial<Record<ReservationEditField, string>>;
  errors: Partial<Record<ReservationEditField | '__all__', string[]>>;
}

function reservationDocumentValue<T>(key: string): T | null {
  const content = document.getElementById(`mladis-reservation-${key}`)?.textContent;
  return content ? JSON.parse(content) as T : null;
}

function ReservationEditFeedback() {
  const message = reservationDocumentValue<string>('edit-feedback');
  return message ? <p className="account-edit-feedback" role="status">{message}</p> : null;
}

function ReservationEditForm({ reservation, token }: { reservation: AccountReservation; token: string }) {
  const [rejected] = useState(() => reservationDocumentValue<ReservationEditState>('edit-state'));
  const [checkIn, setCheckIn] = useState(rejected?.values.check_in ?? reservation.checkIn);
  const [checkOut, setCheckOut] = useState(rejected?.values.check_out ?? reservation.checkOut);
  const [guests, setGuests] = useState(rejected?.values.guests ?? String(reservation.guests));
  const summary = useRef<HTMLDivElement>(null);
  const quote = reservation.pricing.quote(guests, nightsBetween(checkIn, checkOut));
  const formErrors = rejected?.errors.__all__ ?? [];

  useEffect(() => { summary.current?.focus(); }, []);

  function errorAttributes(name: ReservationEditField) {
    return rejected?.errors[name]?.length
      ? { 'aria-invalid': true, 'aria-describedby': `reservation-edit-${name}-error` }
      : {};
  }

  function fieldError(name: ReservationEditField) {
    const errors = rejected?.errors[name];
    return errors?.length
      ? <span className="account-edit-error" id={`reservation-edit-${name}-error`}>{errors.join(' ')}</span>
      : null;
  }

  return (
    <form className="public-booking-form" method="post" action={currentPath()} noValidate>
      <input type="hidden" name="csrfmiddlewaretoken" value={token} />
      <h2>Edit reservation request</h2>
      {rejected && (
        <div className="account-edit-error" ref={summary} tabIndex={-1} role="alert">
          <strong>Changes were not saved.</strong> Review the errors and try again.
          {formErrors.length > 0 && <p>{formErrors.join(' ')}</p>}
        </div>
      )}
      <label>Phone<input name="phone" defaultValue={rejected?.values.phone ?? reservation.phone} required {...errorAttributes('phone')} />{fieldError('phone')}</label>
      <div className="public-form-row">
        <label>Check in<input type="date" name="check_in" value={checkIn} onChange={(event) => setCheckIn(event.target.value)} required {...errorAttributes('check_in')} />{fieldError('check_in')}</label>
        <label>Check out<input type="date" name="check_out" value={checkOut} onChange={(event) => setCheckOut(event.target.value)} required {...errorAttributes('check_out')} />{fieldError('check_out')}</label>
      </div>
      <label>Guests<input type="number" name="guests" min="1" max={reservation.pricing.maxGuests} value={guests} onChange={(event) => setGuests(event.target.value)} required {...errorAttributes('guests')} />{fieldError('guests')}</label>
      <div className="public-price-preview" aria-live="polite">
        <div>
          <span>Estimated stay subtotal</span>
          <strong>{quote.displaySubtotal}</strong>
          <small>{quote.displayNightly}/night · {quote.nights} night{quote.nights === 1 ? '' : 's'}</small>
          <small>Before applicable discounts and adjustments.</small>
        </div>
        <div>
          <span>Recorded request deposit amount</span>
          <strong>{reservation.displayDeposit}</strong>
          <small>Amount only; not evidence of an authorized hold.</small>
        </div>
        <div>
          <span>Guest cap</span>
          <strong>{reservation.pricing.maxGuests}</strong>
          <small>{reservation.pricing.label}</small>
        </div>
      </div>
      <label>Notes<textarea name="message" rows={4} defaultValue={rejected?.values.message ?? reservation.message} {...errorAttributes('message')} />{fieldError('message')}</label>
      <p className="public-price-note">Saving changes updates your request. It does not authorize a payment.</p>
      <button type="submit"><PencilLine size={17} /> Save changes</button>
    </form>
  );
}

function ReservationCancelFeedback() {
  const notices = reservationDocumentValue<Array<{ level: string; text: string }>>('cancel-feedback');
  const summary = useRef<HTMLDivElement>(null);
  useEffect(() => { summary.current?.focus(); }, []);
  if (!notices?.length) return null;

  return (
    <div className="account-cancel-feedback" ref={summary} tabIndex={-1} aria-label="Cancellation outcome">
      {notices.map(({ level, text }) => (
        <p key={text} className={level === 'success' ? 'account-edit-feedback' : 'account-edit-error'}
          role={level === 'success' ? 'status' : 'alert'}>{text}</p>
      ))}
    </div>
  );
}

function ReservationCancelForm({ reservation, token }: { reservation: AccountReservation; token: string }) {
  return (
    <form className="public-booking-form" method="post" action={currentPath()}>
      <input type="hidden" name="csrfmiddlewaretoken" value={token} />
      <h2>Cancel reservation</h2>
      <p>{reservation.canCancel ? 'This reservation is currently inside the cancellation window.' : 'This reservation cannot be canceled online under the current policy.'}</p>
      <label>Reason (optional)<textarea name="reason" rows={4} /></label>
      <button type="submit" disabled={!reservation.canCancel}>Confirm cancellation</button>
    </form>
  );
}


// ─────────────────────────────────────────────────────────────────────────────
// Admin Experience
// ─────────────────────────────────────────────────────────────────────────────

function AdminExperience({ language }: { language: Language }) {
  void language;
  const [adminData, setAdminData] = useState<AdminSnapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionMessage, setActionMessage] = useState('');

  useEffect(() => {
    let active = true;
    fetch('/api/admin/reservations', {
      credentials: 'include',
      headers: { Accept: 'application/json' },
    })
      .then(async (response) => {
        if (!active) return;
        if (!response.ok) {
          throw new Error('Failed to load admin data');
        }
        const data = await response.json();
        setAdminData(data as AdminSnapshot);
        setLoading(false);
      })
      .catch(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const handleStatusChange = async (reservationId: number, newStatus: string) => {
    setActionMessage('Updating...');
    try {
      const response = await fetch(`/api/admin/reservations/${reservationId}/status`, {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken(),
        },
        body: JSON.stringify({ status: newStatus }),
      });

      if (response.ok) {
        setActionMessage('Status updated successfully');
        // Refresh data
        const refreshResponse = await fetch('/api/admin/reservations', {
          credentials: 'include',
          headers: { Accept: 'application/json' },
        });
        const data = await refreshResponse.json();
        setAdminData(data as AdminSnapshot);
        setTimeout(() => setActionMessage(''), 3000);
      } else {
        setActionMessage('Failed to update status');
      }
    } catch {
      setActionMessage('Error updating status');
    }
  };

  if (loading) {
    return (
      <section className="public-admin-v4">
        <div className="public-admin-v4__hero">
          <div>
            <span>Admin workspace</span>
            <h1>Loading command center</h1>
            <p>Pulling reservation status, revenue, and action queues.</p>
          </div>
        </div>
      </section>
    );
  }

  if (!adminData) {
    return (
      <section className="public-admin-v4">
        <div className="public-admin-v4__hero">
          <div>
            <span>Admin workspace</span>
            <h1>Permission needed</h1>
            <p>Unable to load admin data. Please check that this account has staff access.</p>
          </div>
        </div>
      </section>
    );
  }

  const adminMetrics = [
    { label: 'Pending', value: String(adminData.pendingCount), icon: <Clock size={18} />, tone: 'orange' },
    { label: 'Confirmed', value: String(adminData.confirmedCount), icon: <CheckCircle2 size={18} />, tone: 'green' },
    { label: 'Cancelled', value: String(adminData.cancelledCount), icon: <XCircle size={18} />, tone: 'red' },
    { label: 'Revenue', value: adminData.totalRevenue, icon: <DollarSign size={18} />, tone: 'blue' },
  ];
  const adminTiles = [
    { label: 'Records', text: 'Protected system tables', href: '/admin/', icon: <ShieldCheck size={20} />, tone: 'blue' },
    { label: 'Brand', text: 'Logo, site text, public settings', href: '/admin/bookings/sitesettings/1/change/', icon: <Sparkles size={20} />, tone: 'green' },
    { label: 'Reservations', text: 'Requests, guests, imported stays', href: '/ops/reservations/', icon: <CalendarDays size={20} />, tone: 'orange' },
    { label: 'Reports', text: 'Revenue, agent, customer signals', href: '/ops/reports/', icon: <FileText size={20} />, tone: 'indigo' },
    { label: 'Maintenance', text: 'Work orders and evidence', href: '/ops/maintenance/', icon: <PencilLine size={20} />, tone: 'teal' },
    { label: 'Agent', text: 'FAQ training and questions', href: '/ops/agent/', icon: <Bot size={20} />, tone: 'violet' },
  ];

  return (
    <section className="public-admin-v4">
      <div className="public-admin-v4__hero">
        <div>
          <span>Admin workspace</span>
          <h1>Command center</h1>
          <p>Protected records, booking controls, brand settings, reports, and agent operations in one workspace.</p>
        </div>
        <div className="public-admin-v4__hero-actions">
          <a href="/admin/"><ShieldCheck size={17} /> Records</a>
          <a href="/ops/dashboard/"><Home size={17} /> Ops dashboard</a>
        </div>
      </div>

      {actionMessage && (
        <div className="public-admin-v4__notice" role="status">
          {actionMessage}
        </div>
      )}

      <div className="public-admin-v4__metrics">
        {adminMetrics.map((metric) => (
          <article className={`public-admin-v4__metric public-admin-v4__metric--${metric.tone}`} key={metric.label}>
            <span>{metric.icon}</span>
            <strong>{metric.value}</strong>
            <small>{metric.label}</small>
          </article>
        ))}
      </div>

      <div className="public-admin-v4__tiles">
        {adminTiles.map((tile) => (
          <a className={`public-admin-v4__tile public-admin-v4__tile--${tile.tone}`} href={tile.href} key={tile.label}>
            <span>{tile.icon}</span>
            <strong>{tile.label}</strong>
            <small>{tile.text}</small>
          </a>
        ))}
      </div>

      <article className="public-admin-v4__panel">
        <div className="public-admin-v4__panel-head">
          <div>
            <span>Reservation queue</span>
            <h2>{adminData.reservations.length} records</h2>
          </div>
          <a href="/ops/reservations/">Open reservations <ArrowUpRight size={16} /></a>
        </div>

        {adminData.reservations.length === 0 ? (
          <p className="public-admin-v4__empty">No reservations in the system yet.</p>
        ) : (
          <div className="public-admin-v4__records">
            {adminData.reservations.map((reservation) => (
              <article className="public-admin-v4__record" key={reservation.id}>
                <div>
                  <strong>{reservation.guestName}</strong>
                  <small>{reservation.guestEmail}</small>
                  {reservation.phone && <small>{reservation.phone}</small>}
                </div>
                <div>
                  <span>Stay</span>
                  <strong>{reservation.stayName}</strong>
                </div>
                <div>
                  <span>Dates</span>
                  <strong>{formatDate(reservation.checkIn)} → {formatDate(reservation.checkOut)}</strong>
                  <small>{reservation.guests} guests</small>
                </div>
                <div>
                  <span>Total</span>
                  <strong>{reservation.totalDisplay}</strong>
                  <small>{reservation.createdAt}</small>
                </div>
                <div className="public-admin-v4__record-actions">
                  <span className={`public-admin-v4__status public-admin-v4__status--${reservation.status}`}>
                    {reservation.status}
                  </span>
                  {reservation.status === 'pending' && (
                    <div>
                      <button type="button" onClick={() => handleStatusChange(reservation.id, 'confirmed')}>Confirm</button>
                      <button type="button" onClick={() => handleStatusChange(reservation.id, 'cancelled')}>Cancel</button>
                    </div>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </article>
    </section>
  );
}

export function PublicSitePage() {
  const service = useMemo(() => PublicSiteFactory.create(), []);
  const [snapshot, setSnapshot] = useState<PublicSiteSnapshot | null>(null);
  const [userContext, setUserContext] = useState<PublicUserContext | null>(null);
  const [error, setError] = useState('');
  const [language, setLanguage] = useState<Language>(() => (window.localStorage.getItem('mladis_language') === 'es' ? 'es' : 'en'));
  const [navOpen, setNavOpen] = useState(false);
  const [analyticsConsent, setAnalyticsConsent] = useState<'unknown' | 'granted' | 'denied'>(() => {
    const cookie = document.cookie.split('; ').find((row) => row.startsWith('mladis_analytics_consent='));
    return cookie?.split('=')[1] === 'granted' ? 'granted' : cookie?.split('=')[1] === 'denied' ? 'denied' : 'unknown';
  });

  useEffect(() => {
    window.localStorage.setItem('mladis_language', language);
  }, [language]);

  useEffect(() => {
    if (analyticsConsent !== 'granted') return;
    const slug = window.location.pathname.match(/^\/stays\/([^/]+)\/?$/)?.[1] ?? '';
    if (window.location.pathname === '/' || slug) void recordMarketingEvent('landing_visit', slug);
  }, [analyticsConsent]);

  function chooseAnalyticsConsent(choice: 'granted' | 'denied') {
    const secure = window.location.protocol === 'https:' ? '; secure' : '';
    document.cookie = `mladis_analytics_consent=${choice}; path=/; max-age=15552000; samesite=lax${secure}`;
    setAnalyticsConsent(choice);
  }

  useEffect(() => {
    let active = true;
    service
      .loadSite()
      .then((data) => {
        if (!active) return;
        setSnapshot(data);
        setUserContext(PublicUserContext.checking(data.agent));
      })
      .catch((caught: unknown) => {
        if (active) setError(caught instanceof Error ? caught.message : 'Could not load the modern site.');
      });
    return () => {
      active = false;
    };
  }, [service]);

  useEffect(() => {
    if (!snapshot) return undefined;
    let active = true;

    fetch('/api/account/summary/', {
      cache: 'no-store',
      credentials: 'include',
      headers: { Accept: 'application/json' },
    })
      .then(async (response) => {
        if (!active) return;
        const contentType = response.headers.get('content-type') || '';
        if (!response.ok || !contentType.includes('application/json')) {
          setUserContext(PublicUserContext.anonymous(snapshot.agent));
          return;
        }
        const data = await response.json() as ApiAccountUserContext;
        setUserContext(userContextFromApi(data, snapshot.agent));
      })
      .catch(() => {
        if (active) setUserContext(PublicUserContext.anonymous(snapshot.agent));
      });

    return () => {
      active = false;
    };
  }, [snapshot]);

  useEffect(() => {
    if (!snapshot) return undefined;
    const scrollFromHash = window.setTimeout(() => {
      if (window.location.hash === '#booking') scrollToBookingSection();
      if (window.location.hash === '#rules') document.getElementById('rules')?.scrollIntoView();
    }, 80);

    function handleBookingAnchorClick(event: MouseEvent) {
      const target = event.target as HTMLElement | null;
      const anchor = target?.closest<HTMLAnchorElement>('a[href="#booking"], a[href="/#booking"]');
      if (!anchor) return;
      if (!scrollToBookingSection()) return;
      event.preventDefault();
      window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}#booking`);
    }

    document.addEventListener('click', handleBookingAnchorClick);
    return () => {
      window.clearTimeout(scrollFromHash);
      document.removeEventListener('click', handleBookingAnchorClick);
    };
  }, [snapshot]);

  if (!snapshot && !error) return <PublicSiteSkeleton />;
  if (!snapshot) return <main className="public-site"><section className="dashboard-error">{error}</section></main>;

  const resolvedUserContext = userContext ?? PublicUserContext.checking(snapshot.agent);
  const stay = findStayByPath(snapshot);
  const legalKind = legalKindFromPath();
  const path = currentPath();

  let content = <HomeExperience snapshot={snapshot} userContext={resolvedUserContext} language={language} />;
  if (stay) content = <StayDetailExperience snapshot={snapshot} userContext={resolvedUserContext} stay={stay} language={language} />;
  if (path.startsWith('/about')) content = <AboutExperience snapshot={snapshot} userContext={resolvedUserContext} language={language} />;
  if (legalKind) content = <LegalExperience snapshot={snapshot} kind={legalKind} />;
  if (path.startsWith('/ops/admin')) content = <AdminExperience language={language} />;
  if (path.startsWith('/accounts')) content = <AccountExperience snapshot={snapshot} userContext={resolvedUserContext} language={language} />;

  return (
    <main className={`public-site public-site--v4-preview${navOpen ? ' public-site--nav-open' : ''}`}>
      <PublicNav
        snapshot={snapshot}
        userContext={resolvedUserContext}
        language={language}
        navOpen={navOpen}
        onLanguageChange={setLanguage}
        onNavToggle={() => setNavOpen((current) => !current)}
      />
      {content}
      {analyticsConsent === 'unknown' && (
        <AnalyticsConsentBanner language={language} onChoice={chooseAnalyticsConsent} />
      )}
    </main>
  );
}

function AnalyticsConsentBanner({
  language,
  onChoice,
}: {
  language: Language;
  onChoice: (choice: 'granted' | 'denied') => void;
}) {
  return (
    <aside className="public-consent-banner" aria-label={language === 'es' ? 'Preferencias de medición' : 'Measurement preferences'}>
      <p>{language === 'es'
        ? '¿Permites medición anónima de campañas para mejorar las consultas y reservas? No se incluyen nombres, mensajes, pagos ni fechas.'
        : 'Allow anonymous campaign measurement to improve inquiries and bookings? Names, messages, payments, and dates are not included.'}</p>
      <div>
        <button type="button" onClick={() => onChoice('denied')}>{language === 'es' ? 'Solo lo necesario' : 'Necessary only'}</button>
        <button type="button" onClick={() => onChoice('granted')}>{language === 'es' ? 'Permitir medición' : 'Allow measurement'}</button>
      </div>
    </aside>
  );
}

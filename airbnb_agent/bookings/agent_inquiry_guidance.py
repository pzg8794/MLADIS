"""Project Booking's inquiry-first policy into FairAgent guidance."""

import re
from unicodedata import combining, normalize


class AgentInquiryGuidance:
    NO_PAYMENT = (
        "Submitting an initial inquiry does not charge or authorize a payment, "
        "collect a deposit, or start checkout."
    )
    FOLLOW_UP = (
        "MLADIS reviews availability and sends a complete quote. Any later payment "
        "or deposit authorization is a separate step under the confirmed terms."
    )
    NO_PAYMENT_ES = (
        "Enviar una solicitud inicial no genera ningún cargo, no autoriza un pago, "
        "no cobra un depósito ni inicia el proceso de pago."
    )
    FOLLOW_UP_ES = (
        "MLADIS revisa la disponibilidad y envía una cotización completa. Cualquier pago "
        "o autorización de depósito posterior es un paso separado según las condiciones confirmadas."
    )
    BOOKING_STEPS_ES = (
        "Elige el alojamiento, las fechas y la cantidad de huéspedes. "
        "Incluye tu nombre, correo y teléfono en el formulario. Si tienes un cupón, puedes agregarlo."
    )
    _SPANISH = re.compile(
        r"\b(?:hola|cobran?|cobrara|cobro|enviar|envio|solicitud|consulta|autorizan?|"
        r"autoriza|autorizacion|pagar|pago|pagos|tarjeta|deposito|fianza|reserva|"
        r"reservar|huespedes|fechas|disponibilidad|despues|tengo|debo|cuanto|como)\b"
    )
    _PAYMENT = re.compile(
        r"\b(?:pay(?:ment|ments|ing|s)?|paid|charg(?:e[sd]?|ing)|card|checkout|deposits?|stripe|paypal|"
        r"authoriz\w*|pago[s]?|paga(?:n|r|ra)?|cobr\w*|cargo[s]?|tarjeta|deposito|fianza|autoriz\w*)\b"
    )
    _SUBMISSION = re.compile(
        r"\b(?:(?:initial |first )?inquir(?:y|ies)(?: form)?|(?:booking|reservation) (?:form|request)|"
        r"initial request|solicitud(?: inicial| de reserva)?|consulta inicial|formulario(?: de reserva)?)\b"
    )
    _OTHER_PAYMENT = re.compile(
        r"\b(?:refund(?:s|ed|ing)?|cancel\w*|chargeback\w*|reembolso[s]?|reembolsar|devoluc\w*|"
        r"already (?:paid|charged|authorized)|existing (?:payment|reservation|hold)|"
        r"(?:after|once) (?:(?:you |mladis )?confirm\w*|(?:receiv\w* )?(?:the |my |a )?(?:quote|confirmation))|"
        r"(?:pay|payment) later|later payment|reservation (?:is |was )?confirmed|"
        r"when (?:is|are) (?:the |my )?(?:payment|payments) due|"
        r"(?:despues|luego) de (?:la cotizacion|la confirmacion|confirm\w*|recibir (?:la |una )?cotizacion)|"
        r"ya (?:pague|me cobraron|autorice)|(?:pago|autorizacion) posterior)\b"
    )
    _COORDINATION = re.compile(r"\b(?:and|or|but|also|y|e|o|pero|ademas)\s+")
    _PAYMENT_ONLY_TAIL = re.compile(
        r"(?:charg\w*|authoriz\w*|collect\w*|start|cobr\w*|autoriz\w*|inicia\w*) "
        r"(?:(?:me|my|your|a|an|the|any|un|una|el|la|mi) )?"
        r"(?:cards?|payments?|deposits?|checkout|tarjeta|pagos?|deposito)"
        r"(?: al (?:enviar|presentar|mandar) (?:la |una |mi )?(?:solicitud|consulta|formulario)(?: de reserva)?)?[?.!]*"
    )
    _SUBMISSION_LINK = re.compile(
        r"\b(?:submit\w*|send(?:ing)?|the inquiry (?:charge\w*|authoriz\w*|collect\w*|start\w*)|"
        r"booking starts|once started|booking is started|next step|appears|envi\w*|at submission|"
        r"(?:inquiry|booking form|reservation request) (?:opens?|triggers?|requires?|starts?)|"
        r"al recibir (?:la |tu )?solicitud|siguiente paso|aparece)\b"
    )
    _AFTER_SUBMISSION = re.compile(
        r"\b(?:(?:when|after|on|upon|if|by|for) (?:i |you |we )?(?:submit\w*|send\w*)|"
        r"at submission|(?:on|with) (?:the |my |an? )?(?:initial )?inquiry|"
        r"al (?:enviar|presentar|mandar)|(?:con|al hacer) (?:la |mi |una )?(?:solicitud|consulta))\b"
    )
    _INQUIRY_PAYMENT_EFFECT = re.compile(
        r"\b(?:inquir(?:y|ies)|(?:booking|reservation) (?:form|request)|solicitud|consulta|formulario)"
        r"\b(?:\s+[a-z]+){0,3}\s+(?:charg\w*|authoriz\w*|collect\w*|start\w*|"
        r"cobr\w*|autoriz\w*|requiere|inicia)\b"
    )
    _PAYMENT_ACTION = re.compile(
        r"\b(?:charg\w*|authoriz\w*|collect\w*|hold|checkout|"
        r"pay\b|paga(?:n|r|ra)?|cobr\w*|autoriz\w*|retencion)\b"
    )
    _NEGATED_PAYMENT = re.compile(
        r"\b(?:(?:no|never|does not|doesn't|do not|don't|is not|isn't|without)\s+"
        r"(?:pay\w*|charg\w*|deposits?|authorization|authoriz\w*|checkout|collect\w*|start\w*)|"
        r"no\s+(?:cobra\w*|genera\w*|autoriz\w*|inicia\w*|requiere))\b"
    )
    _LEGACY_DEPOSIT_LABEL = re.compile(
        r"^damage deposit\s*:\s*authorization hold through stripe checkout or paypal\.?$"
    )
    _CLAUSE_BREAK = re.compile(
        r"(\n+|;\s*|(?<=[.!?])\s+|,\s+(?:and|but|y|pero)\s+|"
        r"\s+(?:and|but|y|e|pero)\s+(?=(?:at submission\b|al enviar\b|(?:the |el |la )?(?:initial )?"
        r"(?:inquiry|(?:booking|reservation) (?:form|request)|form|solicitud|consulta|formulario)\s)))",
        re.IGNORECASE,
    )

    @staticmethod
    def _fold(value):
        return "".join(char for char in normalize("NFKD", value.casefold()) if not combining(char))

    @classmethod
    def spanish(cls, text):
        return bool(cls._SPANISH.search(cls._fold(text)))

    @classmethod
    def policy(cls, message=""):
        if cls.spanish(message):
            return f"{cls.NO_PAYMENT_ES} {cls.FOLLOW_UP_ES}"
        return f"{cls.NO_PAYMENT} {cls.FOLLOW_UP}"

    @classmethod
    def is_inquiry_payment_question(cls, message):
        text = cls._fold(message)
        return bool(
            cls._PAYMENT.search(text)
            and cls._SUBMISSION.search(text)
            and (
                cls._AFTER_SUBMISSION.search(text)
                or cls._INQUIRY_PAYMENT_EFFECT.search(text)
                or re.search(r"\b(?:submit\w*|send\w*) (?:an? |the |my )?(?:initial )?inquiry\b", text)
            )
            and not cls.should_defer_inquiry_faq(message)
        )

    @classmethod
    def should_defer_inquiry_faq(cls, message):
        text = cls._fold(message)
        return bool(
            cls._SUBMISSION.search(text)
            and (
                cls._OTHER_PAYMENT.search(text)
                or (
                    cls._PAYMENT.search(text)
                    and (
                        text.count("?") > 1
                        or any(
                            not cls._PAYMENT_ONLY_TAIL.fullmatch(text[match.end():])
                            for match in cls._COORDINATION.finditer(text)
                        )
                    )
                )
            )
        )

    @classmethod
    def is_later_payment_question(cls, message):
        text = cls._fold(message)
        return bool(cls._OTHER_PAYMENT.search(text))

    @classmethod
    def faq_answer(cls, category, question, answer, message):
        """Project known booking FAQs, preserving confident matching and stored text."""
        key = cls._fold(question).rstrip("?. ")
        if category == "booking" and key == "how do i book a stay":
            steps = cls.BOOKING_STEPS_ES if cls.spanish(message) else cls.context_lines(answer)
            old_follow_up = "A MLADIS admin reviews availability and confirms the reservation by email."
            steps = steps.removesuffix(old_follow_up).rstrip()
            return f"{steps} {cls.policy(message)}".strip()
        if category not in {"booking", "deposit", "payment", "pricing"}:
            return answer
        projected = cls.context_lines(answer)
        if projected == answer:
            return answer
        if cls.is_later_payment_question(message):
            return None
        # The historical seeded answers promise specific mechanics without a confirmed quote.
        if (category, key) in {
            ("deposit", "how does the damage deposit work"),
            ("payment", "do you accept stripe or paypal"),
        }:
            return cls.policy(message)
        return f"{projected} {cls.policy(message)}".strip()

    @classmethod
    def _conflicts_in_context(cls, snippet):
        text = cls._fold(snippet)
        if cls._LEGACY_DEPOSIT_LABEL.fullmatch(text):
            return True
        return bool(
            cls._PAYMENT.search(text)
            and cls._PAYMENT_ACTION.search(text)
            and cls._SUBMISSION_LINK.search(text)
            and not cls._NEGATED_PAYMENT.search(text)
        )

    @classmethod
    def context_lines(cls, text):
        parts = cls._CLAUSE_BREAK.split(text)
        kept = []
        separator = ""
        dropped = False
        for i in range(0, len(parts), 2):
            clause = parts[i]
            if cls._conflicts_in_context(clause):
                dropped = True
                continue
            if clause:
                if kept:
                    if dropped and separator.strip().startswith(","):
                        separator = "; "
                    kept.append(separator)
                kept.append(clause)
            separator = parts[i + 1] if i + 1 < len(parts) else ""
            dropped = False
        return "".join(kept).strip()

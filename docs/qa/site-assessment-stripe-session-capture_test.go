// Copy this test into pkg/stripeauth of pinned Stripe CLI v1.56.2.
// The child is kernel-denied all network access except its fixture Unix socket.
package stripeauth_test

import (
	"bufio"
	"context"
	"errors"
	"io"
	"net"
	"net/http"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"slices"
	"strconv"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/stripe/stripe-cli/pkg/proxy"
	"github.com/stripe/stripe-cli/pkg/stripe"
	"github.com/stripe/stripe-cli/pkg/stripeauth"
)

const (
	discoveryDevice   = "mladis-wss-authority-discovery"
	reconstructedForm = "device_name=mladis-wss-authority-discovery&websocket_features%5B%5D=webhooks"
	plainPlaceholder  = "sk_test_offline_placeholder"
	oakPlaceholder    = "oak_offline_placeholder"
)

func TestMLADISSessionCapture(t *testing.T) {
	if runtime.GOOS != "darwin" {
		t.Fatal("this fixture requires macOS sandbox-exec")
	}
	dir, err := os.MkdirTemp(os.Getenv("TMPDIR"), "session-")
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		if err := os.Remove(dir); err != nil {
			t.Error("fixture socket directory was not empty")
		}
	})
	path := filepath.Join(dir, "fixture")
	listener, err := net.Listen("unix", path)
	if err != nil {
		t.Fatal(err)
	}
	replies := []struct {
		status int
		body   string
	}{
		{200, `{"secret":"synthetic_success_only"}`},
		{400, `{"error":{"code":"fixture_rejection","message":"fixture data do not log"}}`},
		{400, `{"error":{"code":"fixture_rejection","message":"fixture data do not log"}}`},
		{400, "not JSON"},
		{200, `{"secret":"synthetic_success_only"}`},
	}
	var received []struct {
		req  *http.Request
		form string
	}
	var capturesMu sync.Mutex
	server := &http.Server{
		ReadHeaderTimeout: time.Second,
		Handler: http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
			raw, err := io.ReadAll(io.LimitReader(req.Body, 4096))
			if err != nil {
				t.Error("fixture body read failed")
				return
			}
			capturesMu.Lock()
			i := len(received)
			received = append(received, struct {
				req  *http.Request
				form string
			}{req.Clone(context.Background()), string(raw)})
			capturesMu.Unlock()
			if i >= len(replies) {
				w.WriteHeader(409)
				return
			}
			w.Header().Set("Connection", "close")
			w.WriteHeader(replies[i].status)
			_, _ = io.WriteString(w, replies[i].body)
		}),
	}
	done := make(chan struct{})
	go func() {
		defer close(done)
		_ = server.Serve(listener)
	}()
	t.Cleanup(func() {
		_ = server.Close()
		<-done
	})

	ctx, cancel := context.WithTimeout(context.Background(), 8*time.Second)
	defer cancel()
	child := exec.CommandContext(ctx, "/usr/bin/sandbox-exec", "-D", "FIXTURE="+path, "-p",
		`(version 1)(allow default)(deny file-write*)(deny network*)
		(allow network-outbound (remote unix-socket (literal (param "FIXTURE"))))`,
		os.Args[0], "-test.run=^TestMLADISSessionCaptureChild$", "--", "mladis-offline-child")
	child.Env = []string{"PATH=/usr/bin:/bin", "HOME=" + dir,
		"STRIPE_CLI_UNIX_SOCKET=" + path,
		"DO_NOT_TRACK=1", "STRIPE_CLI_TELEMETRY_OPTOUT=1"}
	out, err := child.CombinedOutput()
	if err != nil || string(out) != "PASS\n" {
		t.Fatalf("network-denied fixture child did not complete: %v", err)
	}
	_ = server.Shutdown(ctx)
	<-done
	capturesMu.Lock()
	defer capturesMu.Unlock()
	if len(received) != len(replies) {
		t.Fatalf("expected exactly five local requests, got %d", len(received))
	}

	// Only synthetic values appear in the reconstructed request. Parse it as
	// an HTTP message so header presence and form bytes can be compared.
	prior, err := http.ReadRequest(bufio.NewReader(strings.NewReader(
		"POST /v1/stripecli/sessions HTTP/1.1\r\nHost: api.stripe.com\r\n" +
			"Authorization: Bearer " + plainPlaceholder + "\r\n" +
			"Stripe-Version: 2019-03-14\r\nContent-Type: application/x-www-form-urlencoded\r\n" +
			"Content-Length: " + strconv.Itoa(len(reconstructedForm)) + "\r\nConnection: close\r\n\r\n" + reconstructedForm,
	)))
	if err != nil {
		t.Fatal("synthetic request reconstruction did not parse")
	}
	for i, exchange := range received {
		req := exchange.req
		if req.Method != prior.Method || req.Host != prior.Host || req.URL.Path != prior.URL.Path ||
			req.URL.RawQuery != "" || req.Header.Get("Content-Type") != prior.Header.Get("Content-Type") {
			t.Fatal("CLI method, authority, path or content type did not match")
		}
		if req.Header.Get("User-Agent") == "" || req.Header.Get("X-Stripe-Client-User-Agent") == "" ||
			req.Header.Get("Accept-Encoding") != "identity" || req.Header.Get("Stripe-Version") != "" {
			t.Fatal("CLI session identification or version behavior differed from the expected source")
		}
		if i < 4 && exchange.form != reconstructedForm {
			t.Fatal("single-feature native CLI form differed from the reconstructed form")
		}
		if i == 2 {
			if req.Header.Get("Authorization") != "Bearer "+oakPlaceholder ||
				req.Header.Get("Stripe-Context") != "fixture_context" || req.Header.Get("Stripe-Livemode") != "false" {
				t.Fatal("synthetic OAK classification did not set explicit context and mode")
			}
		} else if req.Header.Get("Authorization") != prior.Header.Get("Authorization") ||
			req.Header.Get("Stripe-Context") != "" || req.Header.Get("Stripe-Livemode") != "" {
			t.Fatal("plain API-key header rules did not match reconstruction")
		}
	}
	if prior.Header.Get("Stripe-Version") != "2019-03-14" || prior.Header.Get("User-Agent") != "" ||
		prior.Header.Get("X-Stripe-Client-User-Agent") != "" || prior.Header.Get("Accept-Encoding") != "" {
		t.Fatal("reconstructed request did not preserve the four header differences")
	}
	form, err := url.ParseQuery(received[4].form)
	if err != nil || len(form) != 2 || form.Get("device_name") != discoveryDevice ||
		!slices.Equal(form["websocket_features[]"], []string{"webhooks", "destinations"}) {
		t.Fatal("native CLI did not repeat the feature array key for multiple features")
	}
	t.Log("actual native request capture: endpoint and form match; four request-header differences verified")
	t.Log("synthetic 200, 400, unstructured 400, plain key and OAK assertions passed")
}

func TestMLADISSessionCaptureChild(t *testing.T) {
	if len(os.Args) == 0 || os.Args[len(os.Args)-1] != "mladis-offline-child" {
		return
	}
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Second)
	defer cancel()
	base, _ := url.Parse(stripe.DefaultAPIBaseURL)
	plain := &stripe.Client{BaseURL: base, Credentials: stripe.NewAPIKeyCredentials(plainPlaceholder)}
	action := stripeauth.CreateSessionRequest{DeviceName: discoveryDevice, WebSocketFeatures: []string{"webhooks"}}
	if got, err := proxy.GetSessionSecret(ctx, plain, discoveryDevice); err != nil || got != "synthetic_success_only" {
		t.Fatal("pinned CLI one-session authorizer did not parse the fixture reply")
	}
	assert400 := func(err error, code string, oak bool) {
		t.Helper()
		var failure *stripeauth.AuthorizeHTTPError
		if !errors.As(err, &failure) || failure.StatusCode != 400 ||
			failure.ErrorCode != code || failure.HasOAKContext != oak ||
			stripeauth.IsMorePermissionsRequiredError(err) {
			t.Fatal("unexpected synthetic status or error classification")
		}
	}
	// The real no-forwarding proxy stops on the simulated 400. The parent
	// enforces total request count and all fixture headers.
	_, err := proxy.GetSessionSecret(ctx, plain, discoveryDevice)
	assert400(err, "fixture_rejection", false)
	oak := &stripe.Client{BaseURL: base, Credentials: stripe.NewOAKCredentials(oakPlaceholder, "fixture_context", false)}
	_, err = stripeauth.NewClient(oak, nil).Authorize(ctx, action)
	assert400(err, "fixture_rejection", true)
	_, err = stripeauth.NewClient(plain, nil).Authorize(ctx, action)
	assert400(err, "", false)
	action.WebSocketFeatures = []string{"webhooks", "destinations"}
	if _, err := stripeauth.NewClient(plain, nil).Authorize(ctx, action); err != nil {
		t.Fatal("multi-feature fixture request did not succeed")
	}
}

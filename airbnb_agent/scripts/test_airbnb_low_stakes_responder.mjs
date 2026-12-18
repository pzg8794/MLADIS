import assert from "node:assert/strict";
import test from "node:test";
import { processUnreadAirbnbMessages } from "./airbnb_low_stakes_responder.mjs";

function fixture({ changed = false } = {}) {
  const calls = [];
  let reads = 0;
  const tab = {
    goto: async () => {},
    playwright: {
      waitForLoadState: async () => {},
      waitForTimeout: async () => {},
      locator: (selector) => ({
        evaluateAll: async (extract) => {
          if (selector.includes("inbox_list_")) return extract([
            { getAttribute: () => "inbox_list_7", textContent: "Unread. Mock" },
            { getAttribute: () => "inbox_list_8", textContent: "Already read" },
          ]);
          if (selector.includes("/rooms/")) return [];
          reads++;
          return extract([{
            querySelectorAll: () => [{ getAttribute: () => "Test · Guest" }],
            querySelector: () => ({ innerText: changed && reads > 1 ? "Different" : "Original" }),
          }]);
        },
      }),
      getByRole: () => ({ count: async () => 1, first: () => ({ click: async () => calls.push("unread") }) }),
    },
  };
  const responseClient = {
    async prepare(payload, options) {
      assert.equal(payload.thread_key, "7");
      calls.push(options.authorizeLowStakes);
      return { status: "authorized" };
    },
    async claim() { assert.fail("Must stop before claim"); },
  };
  return { tab, responseClient, calls };
}

for (const send of [undefined, false, "false"]) {
  test("Dry run cannot send despite unexpected authorization: " + typeof send + " " + send, async () => {
    const input = fixture();
    const result = await processUnreadAirbnbMessages({ ...input, send });
    assert.deepEqual(input.calls, [false, "unread"]);
    assert.equal(result.held, 1);
    assert.equal(result.sent, 0);
  });
}

test("A changed message invalidates an earlier authorization", async () => {
  const input = fixture({ changed: true });
  const result = await processUnreadAirbnbMessages({ ...input, send: true });
  assert.deepEqual(input.calls, [true, "unread"]);
  assert.equal(result.sent, 0);
});

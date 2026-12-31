import assert from "node:assert/strict";
import {
  comboRefreshDecision,
  finishedJobKey,
  loadRefreshedKeys,
  saveRefreshedKeys,
} from "../web/job_refresh.js";

const done = {
  id: "download-10",
  kind: "download",
  status: "done",
  updated_at: 20,
  next_step: "",
};

assert.equal(finishedJobKey(done), "download-10:20");
assert.equal(finishedJobKey({ updated_at: 44 }), "finished:44");
assert.equal(finishedJobKey({ id: "download-10" }), "download-10");

const fresh = new Set();
assert.equal(comboRefreshDecision(done, "running", fresh, false).refresh, true);
assert.equal(comboRefreshDecision(done, "", fresh, true).refresh, true);
assert.equal(comboRefreshDecision(done, "", fresh, false).refresh, false);
assert.equal(comboRefreshDecision(done, "done", fresh, false).refresh, false);

const seen = new Set(["download-10:20"]);
assert.equal(comboRefreshDecision(done, "running", seen, true).refresh, false);

assert.equal(
  comboRefreshDecision({ ...done, kind: "install", next_step: "restart" }, "running", fresh, true).refresh,
  false,
);

const store = {
  data: {},
  getItem(key) {
    return this.data[key] ?? null;
  },
  setItem(key, value) {
    this.data[key] = value;
  },
};
saveRefreshedKeys(store, new Set(["download-10:20"]));
assert.deepEqual([...loadRefreshedKeys(store)], ["download-10:20"]);

console.log("job refresh checks passed");

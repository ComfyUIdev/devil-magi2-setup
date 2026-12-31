/** Decide when a finished download may refresh ComfyUI model lists. */

export const REFRESH_STORE = "devil-magi2-setup-refreshed";

export function isActiveStatus(status) {
  return status === "running" || status === "cancelling";
}

export function finishedJobKey(job) {
  const id = job?.id ? String(job.id) : "";
  const finished = job?.updated_at || job?.started_at || "";
  const stamp = finished === "" || finished == null ? "" : String(finished);
  if (id && stamp) return `${id}:${stamp}`;
  if (id) return id;
  if (stamp) return `finished:${stamp}`;
  return "";
}

export function loadRefreshedKeys(storage) {
  try {
    const raw = storage?.getItem(REFRESH_STORE);
    const list = raw ? JSON.parse(raw) : [];
    return new Set(Array.isArray(list) ? list.filter((item) => typeof item === "string") : []);
  } catch (_) {
    return new Set();
  }
}

export function saveRefreshedKeys(storage, keys) {
  try {
    storage?.setItem(REFRESH_STORE, JSON.stringify([...keys]));
  } catch (_) {
    /* private mode can block storage */
  }
}

export function comboRefreshDecision(job, previousStatus, refreshedKeys, sawActive) {
  if (!job || job.status !== "done") {
    return { refresh: false, key: "", remember: false };
  }
  if (job.kind === "install" || job.kind === "restart" || job.next_step === "restart") {
    return { refresh: false, key: "", remember: false };
  }
  const key = finishedJobKey(job);
  if (!key || refreshedKeys.has(key)) {
    return { refresh: false, key, remember: false };
  }
  const transitioned = isActiveStatus(previousStatus) || !!sawActive;
  return { refresh: transitioned, key, remember: true };
}

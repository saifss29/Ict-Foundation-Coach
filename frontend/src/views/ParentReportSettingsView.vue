<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useStore } from "vuex";

const router = useRouter();
const store = useStore();

const parentEmail = ref("");
const preferences = ref(null);
const loading = ref(false);
const busy = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

let disposed = false;
let controller = null;

async function apiRequest(method = "GET", body = undefined) {
  const accessToken = store.state.auth.accessToken;

  if (!accessToken) {
    await router.push({ name: "login" });
    throw new Error("Abar login koro.");
  }

  controller = new AbortController();

  const response = await fetch(
    `http://127.0.0.1:5000/api/parent-reports${
      method === "POST" ? "/request-verification" : ""
    }`,
    {
      method,
      signal: controller.signal,
      headers: {
        Authorization: `Bearer ${accessToken}`,
        ...(body ? { "Content-Type": "application/json" } : {}),
      },
      ...(body ? { body: JSON.stringify(body) } : {}),
    },
  );

  if (disposed || store.state.auth.accessToken !== accessToken) {
    throw new DOMException("Request cancelled", "AbortError");
  }

  if (response.status === 401) {
    store.commit("auth/CLEAR_AUTH");
    await router.push({ name: "login" });
    throw new Error("Session expire hoyeche. Abar login koro.");
  }

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.error || "Request complete kora jayni.");
  }

  return data;
}

function showError(error) {
  if (!disposed && error?.name !== "AbortError") {
    errorMessage.value =
      error instanceof Error ? error.message : "Abar try koro.";
  }
}

async function loadPreferences() {
  if (loading.value || busy.value) return;

  loading.value = true;
  errorMessage.value = "";

  try {
    const data = await apiRequest();

    if (!disposed) {
      preferences.value = data;
      parentEmail.value = data.parent_email || "";
    }
  } catch (error) {
    showError(error);
  } finally {
    if (!disposed) loading.value = false;
  }
}

async function requestVerification() {
  if (busy.value || loading.value || !preferences.value) return;

  busy.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    await apiRequest("POST", {
      parent_email: parentEmail.value.trim(),
    });

    if (!disposed) {
      preferences.value = {
        parent_email: parentEmail.value.trim(),
        verified: false,
        enabled: false,
      };
      successMessage.value =
        "Verification email pathano hoyeche. Parent link open kore consent confirm korle reports enabled hobe.";
    }
  } catch (error) {
    showError(error);
  } finally {
    if (!disposed) busy.value = false;
  }
}

onMounted(loadPreferences);

onBeforeUnmount(() => {
  disposed = true;
  controller?.abort();
});
</script>

<template>
  <main class="parent-page">
    <header class="parent-hero">
      <div class="hero-copy">
        <p class="eyebrow">KEEP YOUR PARENTS INFORMED</p>
        <h1>Weekly Progress Reports</h1>
        <p class="hero-description">
          Learning progress reports sent directly to your inbox, every week.
        </p>
      </div>

      <svg
        class="parent-hero-art"
        width="180"
        height="140"
        viewBox="0 0 180 140"
        fill="none"
        aria-hidden="true"
      >
        <ellipse cx="91" cy="130" rx="73" ry="7" fill="#0641C4" opacity=".25" />
        <path d="m20 65 54-36 54 36v54H20V65Z" fill="#BAD6FF" />
        <rect x="41" y="14" width="68" height="88" rx="8" fill="#FFFFFF" />
        <rect x="53" y="29" width="43" height="6" rx="3" fill="#2450DB" />
        <rect x="53" y="45" width="9" height="9" rx="2" fill="#DCFCE7" />
        <path
          d="m55 49 2 2 4-5"
          stroke="#16A34A"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
        <rect x="69" y="47" width="26" height="5" rx="2.5" fill="#9BB7F4" />
        <rect x="53" y="62" width="9" height="9" rx="2" fill="#DCFCE7" />
        <path
          d="m55 66 2 2 4-5"
          stroke="#16A34A"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
        <rect x="69" y="64" width="26" height="5" rx="2.5" fill="#9BB7F4" />
        <path d="m20 65 54 35 54-35v54H20V65Z" fill="#E5EEFF" />
        <path d="m20 119 40-35 14 9 14-9 40 35H20Z" fill="#FFFFFF" />
        <rect x="133" y="91" width="11" height="28" rx="3" fill="#FACC15" />
        <rect x="148" y="75" width="11" height="44" rx="3" fill="#FACC15" />
        <rect x="163" y="56" width="11" height="63" rx="3" fill="#FACC15" />
        <path
          d="m125 28 4-8m7 17 8-2"
          stroke="#FACC15"
          stroke-width="4"
          stroke-linecap="round"
        />
      </svg>
    </header>

    <section class="panel parent-settings" :aria-busy="loading || busy">
      <h2>Parent report settings</h2>

      <p v-if="loading" class="settings-loading" role="status">
        Loading report settings…
      </p>

      <div v-if="errorMessage" class="settings-error">
        <p class="error" role="alert">{{ errorMessage }}</p>

        <button
          type="button"
          :disabled="loading || busy"
          @click="loadPreferences"
        >
          Try again
        </button>
      </div>

      <p v-if="successMessage" class="success settings-success" role="status">
        {{ successMessage }}
      </p>

      <template v-if="preferences">
        <div class="report-settings-grid">
          <article class="setting-card">
            <span class="setting-icon" aria-hidden="true">✉</span>

            <div class="setting-copy">
              <p class="setting-label">Report email</p>

              <strong class="report-email">
                {{ preferences.parent_email || "Not added yet" }}
              </strong>

              <span
                v-if="preferences.verified"
                class="verification-badge verified"
              >
                ✓ Verified
              </span>

              <span
                v-else-if="preferences.parent_email"
                class="verification-badge pending"
              >
                Confirmation pending
              </span>
            </div>
          </article>

          <article class="setting-card">
            <span
              class="setting-icon delivery-icon"
              :class="{
                'delivery-enabled': preferences.verified && preferences.enabled,
              }"
              aria-hidden="true"
            >
              ↗
            </span>

            <div class="setting-copy">
              <p class="setting-label">Report delivery</p>

              <strong class="delivery-status">
                {{
                  preferences.verified
                    ? preferences.enabled
                      ? "Enabled"
                      : "Disabled by parent"
                    : preferences.parent_email
                      ? "Parent confirmation pending"
                      : "Not configured"
                }}
              </strong>

              <p class="setting-description">Weekly learning progress report</p>
            </div>
          </article>
        </div>

        <p v-if="preferences.verified" class="verified-notice">
          <svg
            width="21"
            height="21"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
          >
            <rect
              x="5"
              y="10"
              width="14"
              height="11"
              rx="2"
              stroke="currentColor"
              stroke-width="2"
            />
            <path
              d="M8 10V7a4 4 0 0 1 8 0v3"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
            />
          </svg>

          <span> Students cannot change a verified parent email address. </span>
        </p>

        <form
          v-if="!preferences.verified"
          class="parent-email-form"
          @submit.prevent="requestVerification"
        >
          <label for="parent-email">Parent/guardian email</label>

          <input
            id="parent-email"
            v-model="parentEmail"
            type="email"
            required
            maxlength="255"
            autocomplete="email"
            :disabled="busy || loading"
            placeholder="parent@example.com"
          />

          <p class="hint">
            Nijer parent/guardian-er permission niye email dao. Email change ba
            verification resend korle reports abar confirmation-er age bondho
            thakbe.
          </p>

          <div class="actions">
            <button type="submit" :disabled="busy || loading">
              {{ busy ? "Processing…" : "Send verification email" }}
            </button>
          </div>
        </form>
      </template>
    </section>
  </main>
</template>
<style scoped>
/* Parent Reports layout */

.parent-page {
  width: 100%;
  max-width: 90rem;
  margin-inline: auto;
  gap: 1rem;
  align-content: start;
  font-family: system-ui, sans-serif;
}

.parent-page,
.parent-page *,
.parent-page *::before,
.parent-page *::after {
  box-sizing: border-box;
}

.parent-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.5rem;
  min-width: 0;
  padding: 1.25rem 1.75rem;
  border: 1px solid #1268ef;
  border-radius: 1.2rem;
  background: linear-gradient(110deg, #0646f5, #168cf7);
}

.hero-copy {
  min-width: 0;
}

.parent-hero .eyebrow {
  margin-bottom: 0.65rem;
  color: #facc15;
  font-size: 0.75rem;
  letter-spacing: 0.1em;
}

.parent-hero h1 {
  color: #facc15;
  font-size: clamp(1.75rem, 3vw, 2.5rem);
  line-height: 1.2;
  overflow-wrap: anywhere;
}

.hero-description {
  margin: 0.85rem 0 0;
  color: #fff;
  font-size: 0.95rem;
  line-height: 1.7;
}

.parent-hero-art {
  display: block;
  width: 11.25rem;
  height: 8.75rem;
  flex: 0 0 auto;
}

.parent-settings {
  padding: 1.5rem;
  box-shadow: 0 0.4rem 1rem rgb(29 78 216 / 5%);
}

.parent-settings h2 {
  margin: 0;
  color: var(--text-primary);
  font-size: 1.3rem;
  line-height: 1.4;
}

.report-settings-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
  margin-top: 1.25rem;
}

.setting-card {
  display: flex;
  align-items: center;
  gap: 1rem;
  min-width: 0;
  padding: 1.25rem;
  border: 1px solid var(--border-color);
  border-radius: 0.9rem;
  background: var(--nav-hover);
}

.setting-icon {
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  width: 3rem;
  height: 3rem;
  border: 1px solid var(--border-color);
  border-radius: 0.85rem;
  background: var(--surface-color);
  color: var(--accent-color);
  font-size: 1.6rem;
  font-weight: 800;
}

.setting-copy {
  min-width: 0;
}

.setting-label {
  margin: 0 0 0.35rem;
  color: var(--text-secondary);
  font-size: 0.82rem;
}

.report-email,
.delivery-status {
  display: block;
  color: var(--text-primary);
  font-size: clamp(1rem, 1.5vw, 1.3rem);
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.verification-badge {
  display: inline-flex;
  align-items: center;
  margin-top: 0.6rem;
  padding: 0.3rem 0.65rem;
  border-radius: 99px;
  font-size: 0.75rem;
  font-weight: 800;
  line-height: 1.5;
}

.verification-badge.verified {
  background: #dcfce7;
  color: #166534;
}

.verification-badge.pending {
  background: #fff0b8;
  color: #785000;
}

.delivery-icon.delivery-enabled {
  background: #dcfce7;
  border-color: #bbf7d0;
  color: #166534;
}

.setting-description {
  margin: 0.4rem 0 0;
  color: var(--text-secondary);
  font-size: 0.82rem;
  line-height: 1.6;
}

.verified-notice {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin: 1rem 0 0;
  padding: 0.85rem 1rem;
  border: 1px solid #f5df8d;
  border-radius: 0.8rem;
  background: #fff6d5;
  color: #785000;
  font-size: 0.85rem;
  font-weight: 650;
  line-height: 1.6;
}

.verified-notice svg {
  flex: 0 0 auto;
  width: 21px;
  height: 21px;
}

.parent-email-form {
  width: 100%;
  max-width: 42rem;
  margin-top: 1.25rem;
  padding-top: 1.25rem;
  border-top: 1px solid var(--border-color);
}

.settings-loading {
  margin: 1rem 0 0;
  color: var(--text-secondary);
}

.settings-error {
  display: grid;
  justify-items: start;
  gap: 0.75rem;
  margin-top: 1rem;
}

.settings-error .error {
  margin: 0;
}

.settings-success {
  margin: 1rem 0 0;
  padding: 0.85rem;
  border-radius: 0.75rem;
  background: rgb(22 163 74 / 10%);
}

/* Desktop: keep longer settings inside the available page */

@media (min-width: 1100px) {
  :global(.has-sidebar:has(.parent-page) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.parent-page) .app-topbar) {
    position: relative;
    flex-shrink: 0;
    margin-bottom: 0.65rem;
  }

  :global(.has-sidebar:has(.parent-page) .page-transition-wrapper) {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .parent-page {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .parent-hero {
    flex-shrink: 0;
  }

  .parent-settings {
    min-height: 0;
    overflow-y: auto;
  }
}

@media (min-width: 1100px) and (max-height: 780px) {
  .parent-hero {
    padding: 0.85rem 1.25rem;
  }

  .parent-hero-art {
    width: 8rem;
    height: 6rem;
  }
}

@media (max-width: 760px) {
  .report-settings-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 540px) {
  .parent-hero,
  .parent-settings {
    padding: 1.15rem;
  }

  .parent-hero-art {
    display: none;
  }

  .setting-card {
    gap: 0.75rem;
    padding: 1rem;
  }

  .setting-icon {
    width: 2.5rem;
    height: 2.5rem;
    font-size: 1.3rem;
  }
}
</style>

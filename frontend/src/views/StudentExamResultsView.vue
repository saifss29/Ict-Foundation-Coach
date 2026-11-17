<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useStore } from "vuex";

const router = useRouter();
const store = useStore();
const controller = new AbortController();

const exams = ref([]);
const currentPage = ref(0);
const hasMore = ref(false);
const loading = ref(false);
const errorMessage = ref("");

const results = ref({});
const resultErrors = ref({});
const loadingResultId = ref(null);

function formatDate(value) {
  const date = new Date(value);

  if (!value || !Number.isFinite(date.getTime())) {
    return "Date unavailable";
  }

  return new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

async function api(path) {
  const token = store.state.auth.accessToken;

  if (!token) {
    await router.replace("/login");
    throw new Error("Please log in again.");
  }

  const response = await fetch(`http://127.0.0.1:5000${path}`, {
    signal: controller.signal,
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (token !== store.state.auth.accessToken) {
    throw new Error("Your account changed. Reload this page.");
  }

  if (response.status === 401) {
    store.commit("auth/CLEAR_AUTH");
    await router.replace("/login");
    throw new Error("Your session expired. Please log in again.");
  }

  let data;

  try {
    data = await response.json();
  } catch {
    throw new Error("Could not read the server response.");
  }

  if (!response.ok) {
    throw new Error(data.error || "Could not load exam information.");
  }

  return data;
}

async function loadExams(append = false) {
  if (loading.value || loadingResultId.value !== null) return;

  const nextPage = append ? currentPage.value + 1 : 1;

  loading.value = true;
  errorMessage.value = "";

  try {
    const data = await api(`/api/class-exams?page=${nextPage}`);

    if (append) {
      const existingIds = new Set(exams.value.map((exam) => exam.id));

      exams.value.push(
        ...data.exams.filter((exam) => !existingIds.has(exam.id)),
      );
    } else {
      exams.value = data.exams;
      results.value = {};
      resultErrors.value = {};
    }

    currentPage.value = data.pagination.page;
    hasMore.value = data.pagination.has_more;
  } catch (error) {
    if (!controller.signal.aborted) {
      errorMessage.value =
        error instanceof Error ? error.message : "Could not load exams.";
    }
  } finally {
    loading.value = false;
  }
}

async function viewResult(exam) {
  if (
    loading.value ||
    loadingResultId.value !== null ||
    !exam.results_published_at
  ) {
    return;
  }

  loadingResultId.value = exam.id;
  resultErrors.value[exam.id] = "";
  delete results.value[exam.id];

  try {
    const data = await api(
      `/api/class-exams/${encodeURIComponent(exam.id)}/my-result`,
    );

    if (data.exam.id !== exam.id) {
      throw new Error("Unexpected exam response. Refresh the page.");
    }

    results.value[exam.id] = data.result;
  } catch (error) {
    if (!controller.signal.aborted) {
      resultErrors.value[exam.id] =
        error instanceof Error ? error.message : "Could not load your result.";
    }
  } finally {
    loadingResultId.value = null;
  }
}

onMounted(() => loadExams());
onBeforeUnmount(() => controller.abort());
</script>

<template>
  <section class="exam-results-page" :aria-busy="loading">
    <header class="exam-hero">
      <div class="hero-copy">
        <h1>Offline Exam Results</h1>
        <p>
          Class-e deya exam-er schedule ar teacher-published marks ekhane dekho.
          Ekhane shudhu tomar nijer result dekhabe.
        </p>
      </div>

      <svg
        class="exam-hero-art"
        width="176"
        height="150"
        viewBox="0 0 176 150"
        fill="none"
        aria-hidden="true"
      >
        <ellipse cx="91" cy="139" rx="66" ry="8" fill="#0641C4" opacity=".3" />
        <g transform="rotate(8 78 72)">
          <rect x="28" y="14" width="101" height="121" rx="10" fill="#B7D1FF" />
          <rect x="24" y="9" width="101" height="121" rx="10" fill="#FFFFFF" />
          <rect x="41" y="26" width="64" height="10" rx="4" fill="#2450DB" />
          <rect x="41" y="51" width="12" height="12" rx="3" fill="#E5EDFF" />
          <path
            d="m44 57 3 3 5-6"
            stroke="#2450DB"
            stroke-width="2.5"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
          <rect x="61" y="54" width="43" height="5" rx="2.5" fill="#9BB7F4" />
          <rect x="41" y="75" width="12" height="12" rx="3" fill="#E5EDFF" />
          <path
            d="m44 81 3 3 5-6"
            stroke="#2450DB"
            stroke-width="2.5"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
          <rect x="61" y="78" width="43" height="5" rx="2.5" fill="#9BB7F4" />
          <rect x="41" y="101" width="60" height="5" rx="2.5" fill="#CBD9F8" />
        </g>
        <path d="m117 107-8 35 17-8 12 12 4-39" fill="#1945D6" />
        <circle cx="130" cy="96" r="29" fill="#E8AB08" />
        <circle cx="130" cy="93" r="27" fill="#FACC15" />
        <circle cx="130" cy="93" r="21" stroke="#FFE893" stroke-width="2" />
        <path
          d="m130 79 4 8 9 1-7 7 2 9-8-4-8 4 2-9-7-7 9-1 4-8Z"
          fill="#FFF0A3"
        />
        <path
          d="m148 20 4-8m7 19 9-2"
          stroke="#FACC15"
          stroke-width="4"
          stroke-linecap="round"
        />
      </svg>
    </header>

    <div class="results-heading">
      <h2>Your exams</h2>
    </div>

    <div v-if="errorMessage" class="error-state">
      <p class="error" role="alert">{{ errorMessage }}</p>
      <button
        type="button"
        :disabled="loading || loadingResultId !== null"
        @click="loadExams()"
      >
        Try again
      </button>
    </div>

    <p v-if="loading && exams.length === 0" class="intro" role="status">
      Loading your exams...
    </p>

    <p
      v-if="!loading && !errorMessage && exams.length === 0"
      class="empty-state"
    >
      No offline exams yet. Teacher schedule korle ekhane dekhabe.
    </p>

    <div class="exam-list">
      <article v-for="exam in exams" :key="exam.id" class="exam-card">
        <header class="exam-card-top">
          <p class="class-name">{{ exam.classroom_name }}</p>

          <span
            class="status"
            :class="{ 'status-published': exam.results_published_at }"
          >
            {{
              exam.results_published_at
                ? "Results published"
                : "Results pending"
            }}
          </span>
        </header>

        <div class="exam-card-body">
          <h2 class="exam-title">{{ exam.title }}</h2>

          <dl class="exam-meta">
            <div>
              <dt>Starts</dt>
              <dd>{{ formatDate(exam.starts_at) }}</dd>
            </div>

            <div>
              <dt>Ends</dt>
              <dd>{{ formatDate(exam.ends_at) }}</dd>
            </div>

            <div class="marks-tile">
              <dt>Total marks</dt>
              <dd>{{ exam.total_marks }}</dd>
            </div>
          </dl>

          <section v-if="exam.description" class="exam-description">
            <h3>Exam details</h3>
            <p class="instructions">{{ exam.description }}</p>
          </section>
        </div>

        <footer class="exam-card-footer">
          <template v-if="exam.results_published_at">
            <div class="published-actions">
              <p class="published-date">
                Published {{ formatDate(exam.results_published_at) }}
              </p>

              <button
                type="button"
                class="result-button"
                :disabled="loading || loadingResultId !== null"
                @click="viewResult(exam)"
              >
                {{
                  loadingResultId === exam.id
                    ? "Loading result..."
                    : "View my result"
                }}
              </button>
            </div>

            <p v-if="resultErrors[exam.id]" class="error" role="alert">
              {{ resultErrors[exam.id] }}
            </p>

            <div v-if="results[exam.id]" class="result-box" role="status">
              <p class="result-label">YOUR RESULT</p>

              <strong v-if="results[exam.id].is_absent">Absent</strong>

              <strong v-else>
                {{ results[exam.id].obtained_marks }} /
                {{ exam.total_marks }}
              </strong>
            </div>
          </template>

          <p v-else class="pending-note">
            <span class="pending-icon" aria-hidden="true">◷</span>
            Teacher ekhono result publish koreni.
          </p>
        </footer>
      </article>
    </div>

    <button
      v-if="hasMore && !errorMessage"
      type="button"
      class="load-more"
      :disabled="loading || loadingResultId !== null"
      @click="loadExams(true)"
    >
      {{ loading ? "Loading..." : "Load more exams" }}
    </button>
  </section>
</template>

<style scoped>
.exam-results-page {
  display: grid;
  gap: 1.5rem;
  min-width: 0;
  color: var(--text-primary);
}

.page-heading,
.card-heading {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
}

h1,
h2 {
  margin: 0;
  overflow-wrap: anywhere;
}

h1 {
  font-size: clamp(1.75rem, 4vw, 2.5rem);
}

h2 {
  font-size: 1.15rem;
}

.eyebrow,
.result-label {
  margin: 0 0 0.6rem;
  color: var(--accent-color);
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.intro,
.pending-note {
  color: var(--text-secondary);
  line-height: 1.7;
}

.intro {
  margin: 0.75rem 0 0;
}

.class-name {
  margin: 0 0 0.5rem;
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.exam-list {
  display: grid;
  gap: 1rem;
}

.exam-card,
.empty-state,
.error-state {
  min-width: 0;
  padding: 1.5rem;
  border: 1px solid var(--border-color);
  border-radius: 1rem;
  background: var(--surface-color);
}

.empty-state {
  margin: 0;
  color: var(--text-secondary);
  line-height: 1.7;
}

.status {
  padding: 0.4rem 0.65rem;
  border-radius: 0.6rem;
  background: var(--nav-hover);
  color: var(--accent-color);
  font-size: 0.8rem;
  font-weight: 700;
}

.instructions {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  line-height: 1.7;
}

button {
  width: fit-content;
  padding: 0.75rem 1rem;
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  background: var(--page-background);
  color: var(--accent-color);
  cursor: pointer;
  font: inherit;
  font-weight: 700;
}

button:hover:not(:disabled) {
  background: var(--nav-hover);
}

button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

button:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

.result-button {
  margin-top: 1rem;
}

.result-box {
  margin-top: 1rem;
  padding: 1rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
  background: var(--nav-hover);
}

.result-box strong {
  font-size: 1.5rem;
}

.error {
  color: #dc2626;
  line-height: 1.6;
}

.error-state .error {
  margin-top: 0;
}

@media (max-width: 600px) {
  .page-heading,
  .card-heading {
    flex-direction: column;
  }

  .exam-card,
  .empty-state,
  .error-state {
    padding: 1rem;
  }
}
button {
  padding: 0.7rem 1rem;
  border: 0;
  border-radius: 8px;
  background: #4f46e5;
  color: #fff;
  font: inherit;
  cursor: pointer;
  transition:
    transform 0.2s ease,
    background-color 0.2s ease;
}

button:hover:not(:disabled) {
  background: #4338ca;
  color: #fff;
  transform: translateY(-2px);
}

button:active:not(:disabled) {
  transform: scale(0.98);
}

button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

button:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

@media (prefers-reduced-motion: reduce) {
  button {
    transition: none;
  }
}
button {
  border: 1px solid transparent;
  border-radius: 0.65rem;
  padding: 0.75rem 1rem;
  background: #2450db;
  color: #fff;
  font: inherit;
  font-weight: 700;
  cursor: pointer;
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

button:hover:not(:disabled) {
  background: #1d3fb8;
  color: #fff;
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

button:active:not(:disabled) {
  transform: scale(0.98);
}

button:focus-visible {
  outline: 2px solid #2450db;
  outline-offset: 3px;
}

button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
/* Offline Exam Results layout */

.exam-results-page {
  width: 100%;
  max-width: 90rem;
  margin-inline: auto;
  gap: 1rem;
  font-family: system-ui, sans-serif;
}

.exam-results-page,
.exam-results-page *,
.exam-results-page *::before,
.exam-results-page *::after {
  box-sizing: border-box;
}

.exam-hero {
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

.exam-hero h1 {
  color: #facc15;
  font-size: clamp(1.75rem, 3vw, 2.5rem);
  line-height: 1.2;
}

.exam-hero p {
  max-width: 48rem;
  margin: 0.85rem 0 0;
  color: #fff;
  font-size: 0.95rem;
  line-height: 1.7;
}

.exam-hero-art {
  display: block;
  width: 11rem;
  height: 9.375rem;
  flex: 0 0 auto;
}

.results-heading h2 {
  margin: 0;
  font-size: 1.35rem;
  line-height: 1.4;
}

.exam-list {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: stretch;
  gap: 1rem;
  min-width: 0;
}

.exam-card {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: 0.65rem;
  border-radius: 1.1rem;
  box-shadow: 0 0.4rem 1rem rgb(29 78 216 / 5%);
}

.exam-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.65rem;
  padding: 0.85rem 1rem;
  border-radius: 0.8rem;
  background: var(--nav-hover);
}

.exam-card-top .class-name {
  min-width: 0;
  margin: 0;
  color: var(--text-primary);
  font-size: 0.85rem;
  font-weight: 800;
  overflow-wrap: anywhere;
}

.exam-card-top .status {
  flex-shrink: 0;
  background: #fff0b8;
  color: #785000;
  font-size: 0.75rem;
}

.exam-card-top .status-published {
  background: #dcfce7;
  color: #166534;
}

.exam-card-body {
  flex: 1;
  min-width: 0;
  padding: 1rem 0.65rem;
}

.exam-title {
  color: var(--text-primary);
  font-size: 1.4rem;
  line-height: 1.35;
}

.exam-meta {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(0, 0.7fr);
  gap: 0.65rem;
  margin: 1rem 0 0;
}

.exam-meta > div {
  min-width: 0;
  padding: 0.75rem;
  border: 1px solid var(--border-color);
  border-radius: 0.75rem;
  background: var(--page-background);
}

.exam-meta dt {
  color: var(--text-secondary);
  font-size: 0.75rem;
  font-weight: 600;
}

.exam-meta dd {
  margin: 0.35rem 0 0;
  color: var(--text-primary);
  font-size: 0.85rem;
  font-weight: 750;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.exam-meta .marks-tile {
  border-color: #f5df8d;
  background: #fff6d5;
}

.marks-tile dt,
.marks-tile dd {
  color: #785000;
}

.marks-tile dd {
  font-size: 1.3rem;
  line-height: 1.2;
}

.exam-description {
  margin-top: 1rem;
}

.exam-description h3 {
  margin: 0;
  font-size: 0.95rem;
}

.exam-description .instructions {
  margin: 0.5rem 0 0;
  color: var(--text-secondary);
  font-size: 0.88rem;
  line-height: 1.8;
}

.exam-card-footer {
  min-width: 0;
  padding: 0 0.65rem 0.65rem;
}

.exam-card-footer .pending-note {
  display: flex;
  align-items: flex-start;
  gap: 0.65rem;
  margin: 0;
  padding: 0.8rem;
  border: 1px solid var(--border-color);
  border-radius: 0.75rem;
  background: var(--nav-hover);
  color: var(--text-primary);
  font-size: 0.85rem;
  line-height: 1.6;
}

.pending-icon {
  flex-shrink: 0;
  color: var(--accent-color);
  font-size: 1.3rem;
  line-height: 1;
}

.published-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding-top: 0.85rem;
  border-top: 1px solid var(--border-color);
}

.published-date {
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.8rem;
  line-height: 1.6;
}

.published-actions .result-button {
  margin-top: 0;
}

.exam-card-footer .result-box {
  margin-top: 0.85rem;
}

.load-more {
  justify-self: center;
  align-self: center;
}

/* Desktop: cards scroll inside the page */

@media (min-width: 1100px) {
  :global(.has-sidebar:has(.exam-results-page) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.exam-results-page) .app-topbar) {
    position: relative;
    flex-shrink: 0;
    margin-bottom: 0.65rem;
  }

  :global(.has-sidebar:has(.exam-results-page) .page-transition-wrapper) {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .exam-results-page {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .exam-results-page > :not(.exam-list) {
    flex-shrink: 0;
  }

  .exam-list {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    align-content: start;
    padding: 0.25rem;
  }
}

@media (min-width: 1100px) and (max-height: 780px) {
  .exam-hero {
    padding: 0.85rem 1.25rem;
  }

  .exam-hero-art {
    width: 8rem;
    height: 7rem;
  }
}

@media (max-width: 900px) {
  .exam-list {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 600px) {
  .exam-hero {
    padding: 1.25rem;
  }

  .exam-hero-art {
    display: none;
  }

  .exam-card {
    padding: 0.5rem;
  }

  .exam-card-top {
    padding: 0.75rem;
  }

  .exam-meta {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .exam-meta .marks-tile {
    grid-column: 1 / -1;
  }
}
</style>

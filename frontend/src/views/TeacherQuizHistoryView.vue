<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useStore } from "vuex";

const router = useRouter();
const store = useStore();

const quizzes = ref([]);
const page = ref(1);
const hasMore = ref(false);
const busy = ref(false);
const loaded = ref(false);
const errorMessage = ref("");

let active = true;

function learningModeLabel(mode) {
  return (
    {
      personal_growth: "Personal growth",
      exam_preparation: "Exam preparation",
    }[mode] || "Mode unavailable"
  );
}

async function loadHistory(nextPage = 1) {
  if (busy.value) return;

  busy.value = true;
  errorMessage.value = "";

  const token = store.state.auth.accessToken;

  try {
    const response = await fetch(
      `http://127.0.0.1:5000/api/teacher-quizzes?view=history&page=${nextPage}`,
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      },
    );

    if (!active || token !== store.state.auth.accessToken) return;

    if (response.status === 401) {
      store.commit("auth/CLEAR_AUTH");
      await router.replace("/login");
      return;
    }

    let data;

    try {
      data = await response.json();
    } catch {
      throw new Error("Could not read the server response. Try again.");
    }

    if (!active || token !== store.state.auth.accessToken) return;

    if (!response.ok) {
      throw new Error(data.error || "Could not load quiz history.");
    }

    quizzes.value = data.quizzes;
    page.value = data.pagination.page;
    hasMore.value = data.pagination.has_more;
    loaded.value = true;
  } catch (error) {
    if (active && token === store.state.auth.accessToken) {
      errorMessage.value =
        error instanceof Error ? error.message : "Could not load quiz history.";
    }
  } finally {
    if (active) busy.value = false;
  }
}

function openQuiz(quizId) {
  if (busy.value) return;

  router.push({
    name: "teacher-quiz-review",
    params: { quizId },
  });
}

onMounted(() => loadHistory());

onBeforeUnmount(() => {
  active = false;
});
</script>

<template>
  <section class="history-page" :aria-busy="busy">
    <header class="history-hero">
      <div>
        <p class="eyebrow">TEACHER QUIZZES</p>
        <h1>Quiz History</h1>
        <p class="description">
          Review removed quizzes and continue working on drafts.
        </p>
      </div>

      <svg
        class="history-art"
        viewBox="0 0 180 120"
        fill="none"
        aria-hidden="true"
      >
        <ellipse cx="89" cy="108" rx="72" ry="8" fill="#092f99" opacity=".55" />
        <rect
          x="49"
          y="16"
          width="67"
          height="75"
          rx="8"
          fill="#a9ceff"
          transform="rotate(-10 49 16)"
        />
        <rect
          x="63"
          y="8"
          width="67"
          height="75"
          rx="8"
          fill="#f4f8ff"
          transform="rotate(8 63 8)"
        />
        <path
          d="M73 29h42m-42 12h32"
          stroke="#7699ea"
          stroke-width="5"
          stroke-linecap="round"
        />
        <rect x="27" y="52" width="110" height="51" rx="11" fill="#123ba8" />
        <rect x="25" y="49" width="114" height="14" rx="6" fill="#ffd350" />
        <rect x="64" y="74" width="36" height="9" rx="4.5" fill="#ffd350" />
        <circle cx="141" cy="88" r="22" fill="#ffd350" />
        <circle cx="141" cy="88" r="17" fill="#f4f8ff" />
        <path
          d="M141 78v10l7 4"
          stroke="#123ba8"
          stroke-width="3"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
    </header>

    <p v-if="errorMessage" class="error" role="alert">
      {{ errorMessage }}
    </p>

    <section class="panel">
      <p v-if="!loaded && busy" class="description" role="status">
        Loading quiz history...
      </p>

      <p v-else-if="loaded && quizzes.length === 0" class="description">
        No removed quizzes on this page.
      </p>

      <div class="quiz-list">
        <button
          v-for="quiz in quizzes"
          :key="quiz.id"
          type="button"
          class="quiz-item"
          :disabled="busy"
          @click="openQuiz(quiz.id)"
        >
          <span class="quiz-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="24" height="24" fill="none">
              <path
                d="M7 3h7l4 4v13a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Zm7 0v5h4M9 12h6m-6 4h4"
                stroke="currentColor"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </span>

          <span class="quiz-copy">
            <strong>{{ quiz.title }}</strong>
            <span>
              {{ quiz.question_count }} questions ·
              {{ quiz.response_language }} ·
              {{ learningModeLabel(quiz.learning_mode) }}
            </span>
            <span class="open-label">View quiz →</span>
          </span>

          <span class="quiz-status" :class="`status-${quiz.status}`">
            {{ quiz.status }}
          </span>
        </button>
      </div>

      <div v-if="loaded" class="heading-row pagination">
        <button
          type="button"
          :disabled="busy || page <= 1"
          @click="loadHistory(page - 1)"
        >
          Previous
        </button>

        <span>Page {{ page }}</span>

        <button
          type="button"
          :disabled="busy || !hasMore"
          @click="loadHistory(page + 1)"
        >
          Next
        </button>
      </div>
    </section>
  </section>
</template>

<style scoped>
.history-page {
  display: grid;
  gap: 1.5rem;
  min-width: 0;
  color: var(--text-primary);
}

.eyebrow {
  color: var(--accent-color);
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.1em;
}

h1,
h2 {
  margin: 0;
  overflow-wrap: anywhere;
}

h1 {
  font-size: clamp(1.6rem, 4vw, 2.4rem);
}

h2 {
  font-size: 1.2rem;
}

.description {
  color: var(--text-secondary);
  line-height: 1.7;
}

.back-link {
  display: inline-block;
  color: var(--accent-color);
  font-weight: 700;
  text-underline-offset: 4px;
}

.panel {
  min-width: 0;
  padding: 1.5rem;
  background: var(--surface-color);
  border: 1px solid var(--border-color);
  border-radius: 1rem;
}

.heading-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem;
}

button {
  box-sizing: border-box;
  padding: 0.75rem 1rem;
  font: inherit;
  font-weight: 700;
  color: var(--accent-color);
  background: var(--page-background);
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  cursor: pointer;
  transition:
    transform 0.2s ease,
    background-color 0.2s ease;
}

button:hover:not(:disabled) {
  background: var(--nav-hover);
  transform: translateY(-2px);
}

button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

button:focus-visible,
.back-link:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

.quiz-list {
  display: grid;
  gap: 0.75rem;
  margin-top: 1rem;
}

.quiz-item {
  display: grid;
  gap: 0.5rem;
  width: 100%;
  min-width: 0;
  text-align: left;
  overflow-wrap: anywhere;
}

.quiz-item span {
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.quiz-item .open-label {
  color: var(--accent-color);
}

.pagination {
  margin-top: 1rem;
}

.error {
  color: #dc2626;
  line-height: 1.6;
}

@media (max-width: 540px) {
  .panel {
    padding: 1rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  button {
    transition: none;
  }
}
.history-page {
  gap: 1rem;
}

.history-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 1rem;
  padding: clamp(1.2rem, 3vw, 2rem);
  border-radius: 1.2rem;
  background: linear-gradient(110deg, #122eaa, #1359ee 58%, #078cde);
}

.history-hero .eyebrow,
.history-hero .description {
  color: #fff;
}

.history-hero h1 {
  margin-top: 0.35rem;
  color: #ffd350;
  font-size: clamp(2rem, 4vw, 3.4rem);
  line-height: 1.1;
}

.history-hero .description {
  margin: 0.55rem 0 0;
  line-height: 1.5;
}

.history-art {
  display: block;
  width: clamp(7rem, 18vw, 14rem);
}

.quiz-list {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
}

.quiz-item {
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.75rem;
  padding: 0.8rem;
}

.quiz-item .quiz-icon {
  display: grid;
  width: 2.75rem;
  height: 2.75rem;
  place-items: center;
  border-radius: 0.7rem;
  color: #214be0;
  background: #e4ddff;
}

.quiz-item:nth-child(4n + 2) .quiz-icon {
  background: #d7f5e7;
}
.quiz-item:nth-child(4n + 3) .quiz-icon {
  background: #dceaff;
}
.quiz-item:nth-child(4n + 4) .quiz-icon {
  background: #ffe8d9;
}

.quiz-copy {
  display: grid;
  gap: 0.2rem;
}

.quiz-copy strong {
  color: var(--text-primary);
  font-size: 1rem;
}

.quiz-item .quiz-status {
  align-self: start;
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
  color: var(--text-secondary);
  background: var(--nav-hover);
  text-transform: capitalize;
}

.quiz-item .status-draft {
  color: #78350f;
  background: #ffe3a3;
}

.quiz-item .status-published {
  color: #14532d;
  background: #c9f2d7;
}

.pagination {
  justify-content: center;
}

@media (hover: hover) and (pointer: fine) {
  .quiz-item {
    transition:
      background-color 0.2s ease,
      box-shadow 0.2s ease,
      transform 0.2s ease;
  }

  .quiz-item:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  }
}

@media (max-width: 760px) {
  .quiz-list {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 480px) {
  .history-hero {
    grid-template-columns: minmax(0, 1fr);
  }

  .history-art {
    display: none;
  }

  .quiz-item {
    grid-template-columns: auto minmax(0, 1fr);
  }

  .quiz-item .quiz-status {
    grid-column: 2;
    justify-self: start;
  }
}
@media (min-width: 1100px) and (min-height: 700px) {
  :global(.has-sidebar:has(.history-hero) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.history-hero) .app-topbar) {
    flex-shrink: 0;
  }

  :global(.has-sidebar:has(.history-hero) .page-transition-wrapper) {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .history-page {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .history-hero {
    flex-shrink: 0;
    padding-block: 1rem;
  }

  .history-art {
    width: 10rem;
  }

  .history-page > .panel {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
    padding: 1rem;
  }

  .panel > .quiz-list {
    flex: 1;
    min-height: 0;
    align-content: start;
    overflow-y: auto;
    padding: 0.35rem 0.45rem 0.6rem;
  }

  .panel > .pagination {
    flex-shrink: 0;
    margin-top: 0.5rem;
  }
}
</style>

<script setup>
import { computed, onMounted, onUnmounted, ref } from "vue";
import { onBeforeRouteLeave, RouterLink, useRouter } from "vue-router";
import { useStore } from "vuex";
import { confirmAction } from "../services/confirm_dialog";
const props = defineProps({
  historyView: {
    type: Boolean,
    default: false,
  },
  screen: {
    type: String,
    default: "list",
  },
  assignmentId: {
    type: String,
    default: "",
  },
  quizTitle: {
    type: String,
    default: "",
  },
});

const isListScreen = computed(() => props.screen === "list");

function openQuizPage(assignment) {
  router.push({
    name: "student-assignment-play",
    params: { assignmentId: assignment.id },
    query: {
      title: assignment.quiz_title,
      from: props.historyView ? "history" : "active",
    },
  });
}

function openAttemptsPage(assignment) {
  router.push({
    name: "student-assignment-attempts",
    params: { assignmentId: assignment.id },
    query: {
      title: assignment.quiz_title,
      from: props.historyView ? "history" : "active",
    },
  });
}
const router = useRouter();
const store = useStore();

const assignments = ref([]);
const page = ref(1);
const hasMore = ref(false);
const loading = ref(false);
const errorMessage = ref("");
const removeMessage = ref("");
const now = ref(Date.now());

const activeAttempt = ref(null);
const answers = ref({});
const result = ref(null);
const review = ref(null);
const reviewLoading = ref(false);
const actionBusy = ref(false);
const confirmationBusy = ref(false);
const saveMessage = ref("");
const needsSave = ref(false);
const savingAnswers = ref(false);
const serverOffset = ref(0);

const attemptHistory = ref([]);
const historyAssignmentId = ref("");
const historyTitle = ref("");
const historyLoading = ref(false);

const timezoneName = Intl.DateTimeFormat().resolvedOptions().timeZone;
const storageKey = `ict-assignment-attempt-${store.state.auth.currentUser?.id}`;

let clock;
let expiryRequested = false;
let answerRevision = 0;
let disposed = false;

function timestamp(value) {
  if (typeof value !== "string") return NaN;

  const normalized = /(?:Z|[+-]\d{2}:\d{2})$/i.test(value)
    ? value
    : `${value}Z`;

  return new Date(normalized).getTime();
}

function formatDate(value) {
  const milliseconds = timestamp(value);

  if (!Number.isFinite(milliseconds)) return "Unavailable";

  return new Date(milliseconds).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

const assignmentCards = computed(() =>
  assignments.value.map((assignment) => {
    let status = "Available";

    if (now.value < timestamp(assignment.available_at)) {
      status = "Upcoming";
    } else if (now.value >= timestamp(assignment.deadline_at)) {
      status = "Closed";
    }

    return {
      ...assignment,
      status,
      statusClass: status.toLowerCase(),
    };
  }),
);

const remainingSeconds = computed(() => {
  if (!activeAttempt.value) return 0;

  return Math.max(
    0,
    Math.ceil(
      (timestamp(activeAttempt.value.expires_at) -
        (now.value + serverOffset.value)) /
        1000,
    ),
  );
});

const timerLabel = computed(() => {
  const seconds = remainingSeconds.value;

  return `${Math.floor(seconds / 60)}:` + String(seconds % 60).padStart(2, "0");
});

const answeredCount = computed(() => Object.keys(answers.value).length);
const isPlaying = computed(
  () => props.screen === "play" && Boolean(activeAttempt.value),
);
const answerProgress = computed(() => {
  const total = activeAttempt.value?.total_questions;
  return total ? (answeredCount.value / total) * 100 : 0;
});

function errorText(error, fallback) {
  return error instanceof Error ? error.message : fallback;
}

async function api(path, method = "GET", body) {
  const response = await fetch(`http://127.0.0.1:5000${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${store.state.auth.accessToken}`,
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  });

  if (response.status === 401) {
    store.commit("auth/CLEAR_AUTH");

    // Allow the login redirect even if a quiz request was active.
    actionBusy.value = false;
    needsSave.value = false;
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
    throw new Error(data.error || "Could not complete the request.");
  }

  return data;
}

function rememberAttempt(attempt) {
  try {
    sessionStorage.setItem(
      storageKey,
      JSON.stringify({
        assignment_id: attempt.assignment_id,
        id: attempt.id,
        expires_at: attempt.expires_at,
      }),
    );
  } catch {
    // The quiz can still run when browser storage is unavailable.
  }
}

function forgetAttempt() {
  try {
    sessionStorage.removeItem(storageKey);
  } catch {
    // Storage cleanup must not hide a submitted result.
  }
}

function updateHistoryResult(savedResult) {
  if (historyAssignmentId.value !== savedResult.assignment_id) return;

  const item = {
    ...savedResult,
    status: "submitted",
    can_review:
      now.value + serverOffset.value >= timestamp(savedResult.review_at),
  };

  const exists = attemptHistory.value.some(
    (attempt) => attempt.id === savedResult.id,
  );

  attemptHistory.value = exists
    ? attemptHistory.value.map((attempt) =>
        attempt.id === savedResult.id ? { ...attempt, ...item } : attempt,
      )
    : [item, ...attemptHistory.value];
}

function showResult(data) {
  review.value = null;
  result.value = data.result;
  assignments.value = assignments.value.map((assignment) =>
    assignment.id === data.result.assignment_id
      ? { ...assignment, can_remove: !props.historyView }
      : assignment,
  );
  activeAttempt.value = null;
  answers.value = {};
  needsSave.value = false;
  saveMessage.value = data.message;
  updateHistoryResult(data.result);
  forgetAttempt();
}

async function loadAssignments(nextPage = page.value, append = false) {
  if (loading.value || disposed || (append && !hasMore.value)) return;

  loading.value = true;
  errorMessage.value = "";

  try {
    const listView = props.historyView ? "history" : "active";
    const collected = [];

    let loadedPage = append ? page.value : 1;
    let moreAvailable = false;

    // Refresh korle loaded page-gula abar sync hobe.
    const firstPage = append ? nextPage : 1;

    for (
      let requestedPage = firstPage;
      requestedPage <= nextPage;
      requestedPage += 1
    ) {
      const data = await api(
        `/api/quiz-assignments?view=${listView}&page=${requestedPage}`,
      );

      if (disposed) return;

      if (!Array.isArray(data.assignments) || !data.pagination) {
        throw new Error("Could not read the quiz list.");
      }

      // Remove korar por last page empty hoye gele handle korbe.
      if (data.assignments.length === 0 && requestedPage > 1) {
        moreAvailable = false;
        break;
      }

      collected.push(...data.assignments);
      loadedPage = data.pagination.page;
      moreAvailable = Boolean(data.pagination.has_more);

      if (!moreAvailable) break;
    }

    const combined = append ? [...assignments.value, ...collected] : collected;

    assignments.value = [
      ...new Map(
        combined.map((assignment) => [assignment.id, assignment]),
      ).values(),
    ];

    page.value = loadedPage;
    hasMore.value = moreAvailable;
    now.value = Date.now();
  } catch (error) {
    if (!disposed) {
      errorMessage.value = errorText(error, "Could not load assignments.");
    }
  } finally {
    loading.value = false;
  }
}

async function removeAssignment(assignment) {
  if (
    assignment.can_remove !== true ||
    props.historyView ||
    loading.value ||
    actionBusy.value ||
    confirmationBusy.value ||
    historyLoading.value ||
    reviewLoading.value ||
    activeAttempt.value
  ) {
    return;
  }

  const token = store.state.auth.accessToken;
  confirmationBusy.value = true;

  try {
    const accepted = await confirmAction({
      title: "Move this quiz to History?",
      message: `You can still find "${assignment.quiz_title}" and its attempts in Quiz History.`,
      confirmText: "Move to History",
      cancelText: "Cancel",
      variant: "danger",
    });

    if (!accepted || disposed || store.state.auth.accessToken !== token) return;

    actionBusy.value = true;
    errorMessage.value = "";
    removeMessage.value = "";

    try {
      await api(
        `/api/quiz-assignments/${encodeURIComponent(assignment.id)}/remove`,
        "PATCH",
        {},
      );

      if (disposed || store.state.auth.accessToken !== token) return;

      assignments.value = assignments.value.filter(
        (item) => item.id !== assignment.id,
      );
      removeMessage.value = "Quiz moved to History.";
      await loadAssignments();
    } catch (error) {
      if (!disposed) {
        errorMessage.value = errorText(
          error,
          "Could not move quiz to History.",
        );
      }
    } finally {
      actionBusy.value = false;
    }
  } finally {
    confirmationBusy.value = false;
  }
}

async function startQuiz(assignmentId) {
  if (
    actionBusy.value ||
    activeAttempt.value ||
    historyLoading.value ||
    reviewLoading.value
  ) {
    return;
  }

  actionBusy.value = true;
  errorMessage.value = "";

  try {
    const data = await api(
      `/api/quiz-assignments/${assignmentId}/start`,
      "POST",
      {},
    );
    if (disposed) return;

    activeAttempt.value = data.attempt;
    answers.value = { ...data.attempt.answers };
    result.value = null;
    review.value = null;
    needsSave.value = false;
    expiryRequested = false;
    now.value = Date.now();
    serverOffset.value = timestamp(data.attempt.server_time) - now.value;
    saveMessage.value = data.message;
    rememberAttempt(data.attempt);
  } catch (error) {
    if (!disposed) {
      errorMessage.value = errorText(error, "Could not start quiz.");
    }
  } finally {
    actionBusy.value = false;
  }
}

async function sendAnswers(submit = false) {
  if (actionBusy.value || !activeAttempt.value) return;

  const attempt = activeAttempt.value;
  actionBusy.value = true;
  savingAnswers.value = !submit;
  errorMessage.value = "";
  if (!submit) saveMessage.value = "Saving answers...";

  try {
    // Save snapshots in order so a slow request cannot overwrite newer choices.
    do {
      const revision = answerRevision;
      const data = await api(
        `/api/quiz-assignments/${attempt.assignment_id}` +
          `/attempts/${attempt.id}/${submit ? "submit" : "answers"}`,
        submit ? "POST" : "PATCH",
        { answers: { ...answers.value } },
      );
      if (disposed) return;

      if (data.result) {
        showResult(data);
        return;
      }

      needsSave.value = revision !== answerRevision;
      if (!needsSave.value) {
        saveMessage.value = "All selected answers saved.";
      }

      now.value = Date.now();
      serverOffset.value = timestamp(data.attempt.server_time) - now.value;
    } while (!submit && needsSave.value && remainingSeconds.value > 0);
  } catch (error) {
    if (!disposed) {
      errorMessage.value = errorText(
        error,
        submit ? "Could not submit quiz." : "Could not save answers.",
      );
      saveMessage.value = "Request failed. Please retry.";
    }
  } finally {
    savingAnswers.value = false;
    actionBusy.value = false;
  }
}

function answerChanged() {
  answerRevision += 1;
  needsSave.value = true;
  sendAnswers();
}

async function submitQuiz() {
  if (
    disposed ||
    actionBusy.value ||
    confirmationBusy.value ||
    !activeAttempt.value
  ) {
    return;
  }

  const attempt = activeAttempt.value;
  const token = store.state.auth.accessToken;

  confirmationBusy.value = true;

  try {
    if (remainingSeconds.value > 0) {
      const accepted = await confirmAction({
        title: "Submit your quiz?",
        message:
          `You have answered ${answeredCount.value} of ` +
          `${attempt.total_questions} questions.\n\n` +
          "You cannot change your answers after submission.",
        confirmText: "Submit quiz",
        cancelText: "Keep answering",
        variant: "primary",
      });

      if (!accepted) return;
    }

    if (
      disposed ||
      store.state.auth.accessToken !== token ||
      activeAttempt.value?.id !== attempt.id ||
      actionBusy.value
    ) {
      return;
    }

    await sendAnswers(true);
  } finally {
    confirmationBusy.value = false;
  }
}
async function restoreAttempt() {
  let saved;

  try {
    saved = JSON.parse(sessionStorage.getItem(storageKey) || "null");
  } catch {
    forgetAttempt();
    return;
  }

  if (!saved?.assignment_id || !saved?.id || !saved?.expires_at) return;

  if (Date.now() < timestamp(saved.expires_at)) {
    await startQuiz(saved.assignment_id);
    return;
  }

  actionBusy.value = true;

  try {
    const data = await api(
      `/api/quiz-assignments/${saved.assignment_id}` +
        `/attempts/${saved.id}/submit`,
      "POST",
      { answers: {} },
    );

    if (!disposed) showResult(data);
  } catch (error) {
    if (!disposed) {
      errorMessage.value = errorText(error, "Could not restore attempt.");
    }
  } finally {
    actionBusy.value = false;
  }
}

async function loadReview() {
  if (
    !result.value ||
    reviewLoading.value ||
    actionBusy.value ||
    historyLoading.value
  ) {
    return;
  }

  const submittedResult = result.value;
  reviewLoading.value = true;
  errorMessage.value = "";
  review.value = null;

  try {
    const data = await api(
      `/api/quiz-assignments/${submittedResult.assignment_id}` +
        `/attempts/${submittedResult.id}/review`,
    );

    if (disposed || result.value?.id !== submittedResult.id) return;

    review.value = data.review;
  } catch (error) {
    if (!disposed) {
      errorMessage.value = errorText(error, "Could not load quiz review.");
    }
  } finally {
    reviewLoading.value = false;
  }
}

async function loadAttemptHistory(assignment) {
  if (historyLoading.value || actionBusy.value || reviewLoading.value) return;

  historyLoading.value = true;
  errorMessage.value = "";

  try {
    const data = await api(`/api/quiz-assignments/${assignment.id}/attempts`);

    if (disposed) return;

    attemptHistory.value = data.attempts;
    historyTitle.value = assignment.quiz_title;
    historyAssignmentId.value = assignment.id;
  } catch (error) {
    if (!disposed) {
      errorMessage.value = errorText(error, "Could not load attempts.");
    }
  } finally {
    historyLoading.value = false;
  }
}

function openSavedResult(attempt) {
  if (
    attempt.status !== "submitted" ||
    activeAttempt.value ||
    actionBusy.value ||
    reviewLoading.value
  ) {
    return;
  }

  errorMessage.value = "";
  review.value = null;
  result.value = { ...attempt };
  saveMessage.value = "Previously submitted result loaded.";
}

onBeforeRouteLeave(async () => {
  if (!store.getters["auth/isAuthenticated"]) return true;

  if (actionBusy.value || confirmationBusy.value) {
    errorMessage.value = "Wait for the current action to finish.";
    return false;
  }

  if (!needsSave.value) return true;

  const token = store.state.auth.accessToken;

  confirmationBusy.value = true;

  try {
    const accepted = await confirmAction({
      title: "Leave with unsaved answers?",
      message:
        "Some answers have not been saved. Leaving will discard those changes. The quiz timer will continue running.",
      confirmText: "Leave page",
      cancelText: "Stay in quiz",
      variant: "warning",
    });

    if (disposed || store.state.auth.accessToken !== token) return false;

    if (actionBusy.value) {
      errorMessage.value = "Wait for the current request to finish.";
      return false;
    }

    return !needsSave.value || accepted;
  } finally {
    confirmationBusy.value = false;
  }
});
function beforeUnload(event) {
  if (needsSave.value || actionBusy.value) {
    event.preventDefault();
    event.returnValue = "";
  }
}

onMounted(async () => {
  window.addEventListener("beforeunload", beforeUnload);

  clock = window.setInterval(() => {
    now.value = Date.now();

    if (
      activeAttempt.value &&
      remainingSeconds.value === 0 &&
      !actionBusy.value &&
      !expiryRequested
    ) {
      expiryRequested = true;
      sendAnswers(true);
    }
  }, 1000);

  if (isListScreen.value) {
    await loadAssignments(1);
    return;
  }

  if (props.screen === "attempts") {
    await loadAttemptHistory({
      id: props.assignmentId,
      quiz_title: props.quizTitle || "Assigned quiz",
    });
    return;
  }

  if (props.screen === "play") {
    let saved = null;

    try {
      saved = JSON.parse(sessionStorage.getItem(storageKey) || "null");
    } catch {
      // The server can still start or resume the requested quiz.
    }

    if (
      saved?.assignment_id === props.assignmentId &&
      saved?.id &&
      saved?.expires_at
    ) {
      await restoreAttempt();
    } else {
      await startQuiz(props.assignmentId);
    }
  }
});

onUnmounted(() => {
  disposed = true;
  window.clearInterval(clock);
  window.removeEventListener("beforeunload", beforeUnload);
});
</script>

<template>
  <section
    class="assignments-page"
    :class="{
      'assignments-list-page': isListScreen,
      'assigned-play-page': isPlaying,
      'attempt-flow-page': props.screen === 'attempts' || Boolean(result),
    }"
  >
    <header v-if="isListScreen" class="heading-row assignment-hero">
      <div class="assignment-hero-copy">
        <p class="eyebrow">ASSIGNED QUIZZES</p>

        <h1>
          {{
            props.historyView ? "Quiz History" : "Your teacher assigned quizzes"
          }}
        </h1>

        <p class="description">
          {{
            props.historyView
              ? "View quizzes you moved to History."
              : "Start your assigned quizzes and review your attempts."
          }}
        </p>
      </div>

      <div class="header-actions">
        <RouterLink
          class="history-link"
          :to="{
            name: props.historyView
              ? 'student-assignments'
              : 'student-assignment-history',
          }"
        >
          {{ props.historyView ? "Back to Assigned Quizzes" : "Quiz History" }}
        </RouterLink>

        <button type="button" :disabled="loading" @click="loadAssignments()">
          {{ loading ? "Loading..." : "Refresh" }}
        </button>
      </div>

      <svg
        class="quiz-hero-art"
        width="176"
        height="160"
        viewBox="0 0 176 160"
        fill="none"
        aria-hidden="true"
      >
        <rect x="29" y="27" width="110" height="123" rx="16" fill="#1642b6" />
        <rect x="24" y="21" width="110" height="123" rx="16" fill="#6da6ff" />
        <rect x="34" y="33" width="90" height="99" rx="9" fill="#f5f8ff" />

        <path d="M62 24v-7a17 17 0 0 1 34 0v7h9v17H53V24z" fill="#facc15" />
        <circle cx="79" cy="16" r="6" fill="#1e66ed" />

        <g
          stroke="#2450db"
          stroke-width="5"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path
            d="m45 61 4 4 8-9M68 61h38m-61 24 4 4 8-9M68 85h38m-61 24 4 4 8-9M68 109h28"
          />
        </g>

        <path d="m109 115 32-60 16 9-32 60-20 10z" fill="#facc15" />
        <path d="m141 55 5-9a9 9 0 0 1 16 8l-5 10z" fill="#f4a6bf" />
        <path d="m109 115 16 9-20 10z" fill="#17306b" />

        <path
          d="m15 34-6-8m6 29H4m143-31 7-9"
          stroke="#facc15"
          stroke-width="5"
          stroke-linecap="round"
        />
      </svg>
    </header>
    <header
      v-else-if="!isPlaying"
      class="heading-row"
      :class="{
        'attempt-flow-hero': props.screen === 'attempts' || Boolean(result),
      }"
    >
      <div class="attempt-hero-copy">
        <p class="eyebrow">
          {{
            review
              ? "ANSWER REVIEW"
              : result
                ? "QUIZ RESULT"
                : props.screen === "play"
                  ? "ASSIGNED QUIZ"
                  : "MY ATTEMPTS"
          }}
        </p>

        <h1>{{ props.quizTitle || historyTitle || "Assigned quiz" }}</h1>

        <p
          v-if="props.screen === 'attempts' || result"
          class="attempt-hero-description"
        >
          {{
            result
              ? `Attempt ${result.attempt_number} · Submitted`
              : "View your submitted attempts and results."
          }}
        </p>
      </div>

      <div v-if="result" class="attempt-hero-score">
        <strong>{{ result.score }} / {{ result.total_questions }}</strong>
        <span>Score</span>
      </div>

      <svg
        v-else-if="props.screen === 'attempts'"
        class="attempt-hero-art"
        width="150"
        height="130"
        viewBox="0 0 150 130"
        fill="none"
        aria-hidden="true"
      >
        <ellipse cx="78" cy="120" rx="58" ry="7" fill="#0641C4" opacity=".25" />
        <rect x="29" y="18" width="83" height="98" rx="10" fill="#1642B6" />
        <rect x="24" y="12" width="83" height="98" rx="10" fill="#FFFFFF" />
        <rect x="45" y="7" width="41" height="16" rx="5" fill="#FACC15" />
        <rect x="38" y="37" width="12" height="12" rx="3" fill="#E5EDFF" />
        <rect x="59" y="41" width="31" height="5" rx="2.5" fill="#9BB7F4" />
        <rect x="38" y="61" width="12" height="12" rx="3" fill="#E5EDFF" />
        <rect x="59" y="65" width="31" height="5" rx="2.5" fill="#9BB7F4" />
        <rect x="38" y="85" width="12" height="12" rx="3" fill="#E5EDFF" />
        <rect x="59" y="89" width="24" height="5" rx="2.5" fill="#9BB7F4" />
        <circle cx="111" cy="97" r="24" fill="#E8AB08" />
        <circle cx="111" cy="94" r="24" fill="#FACC15" />
        <path
          d="m100 94 8 8 15-17"
          stroke="#FFFFFF"
          stroke-width="5"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
    </header>

    <p
      v-if="!isListScreen && !isPlaying && (actionBusy || historyLoading)"
      class="description"
      role="status"
    >
      {{ props.screen === "play" ? "Loading quiz..." : "Loading attempts..." }}
    </p>

    <p v-if="errorMessage && !isPlaying" class="error" role="alert">
      {{ errorMessage }}
    </p>
    <p v-if="removeMessage" class="description" role="status">
      {{ removeMessage }}
    </p>

    <p
      v-if="isListScreen || (props.screen === 'play' && !isPlaying)"
      class="notice"
    >
      Answer select korle automatically save hobe. Timer shesh hole shudhu
      server-e saved answers submit hobe. Purono result dekhte My attempts click
      koro.
    </p>

    <section v-if="!isListScreen && result" class="attempt-result-workspace">
      <section v-if="!review" class="assignment-card result-summary-panel">
        <div class="heading-row">
          <h2>Your result</h2>
          <span class="badge available">Submitted</span>
        </div>

        <dl class="attempt-result-metrics">
          <div class="result-score-tile">
            <dt>Score</dt>
            <dd>{{ result.score }} / {{ result.total_questions }}</dd>
          </div>

          <div v-if="result.submitted_at">
            <dt>Submitted</dt>
            <dd>{{ formatDate(result.submitted_at) }}</dd>
          </div>

          <div>
            <dt>Review available from</dt>
            <dd>{{ formatDate(result.review_at) }}</dd>
          </div>
        </dl>

        <p v-if="saveMessage" class="result-status-note" role="status">
          {{ saveMessage }}
        </p>

        <footer class="result-summary-footer">
          <p class="description">
            Answers and explanations become available at the scheduled review
            time.
          </p>

          <button
            type="button"
            :disabled="reviewLoading || actionBusy || historyLoading"
            @click="loadReview"
          >
            {{ reviewLoading ? "Loading review..." : "Review answers" }}
            <span aria-hidden="true">→</span>
          </button>
        </footer>
      </section>

      <section v-else class="answer-review-panel">
        <header class="review-panel-heading">
          <h2>Review your answers</h2>
          <p class="description">
            {{ review.quiz_title }} · Attempt {{ review.attempt_number }}
          </p>
        </header>

        <div
          class="review-list answer-review-list quiz-no-copy"
          tabindex="0"
          aria-label="Quiz answers and explanations"
          @copy.prevent
          @dragstart.prevent
        >
          <article
            v-for="(question, index) in review.questions"
            :key="question.id"
            class="review-question answer-review-card"
          >
            <div class="heading-row review-question-heading">
              <div class="review-question-title">
                <span class="review-question-number">{{ index + 1 }}</span>
                <h3>{{ question.question_text }}</h3>
              </div>

              <span
                class="badge"
                :class="question.is_correct ? 'available' : 'closed'"
              >
                {{
                  question.selected_option === null
                    ? "Unanswered"
                    : question.is_correct
                      ? "✓ Correct"
                      : "Incorrect"
                }}
              </span>
            </div>

            <ul class="review-options">
              <li
                v-for="option in ['A', 'B', 'C', 'D']"
                :key="option"
                :class="{
                  'review-option-correct': question.correct_option === option,
                  'review-option-wrong':
                    question.selected_option === option &&
                    question.correct_option !== option,
                }"
              >
                <span class="review-option-key">{{ option }}</span>

                <div class="review-option-copy">
                  <span>
                    {{ question[`option_${option.toLowerCase()}`] }}
                  </span>

                  <div
                    v-if="
                      question.selected_option === option ||
                      question.correct_option === option
                    "
                    class="review-option-labels"
                  >
                    <small v-if="question.selected_option === option">
                      Your answer
                    </small>

                    <small v-if="question.correct_option === option">
                      Correct answer
                    </small>
                  </div>
                </div>
              </li>
            </ul>

            <dl class="review-answer-summary">
              <div>
                <dt>Your answer</dt>
                <dd>{{ question.selected_option || "Not answered" }}</dd>
              </div>

              <div>
                <dt>Correct answer</dt>
                <dd>{{ question.correct_option }}</dd>
              </div>
            </dl>

            <div class="review-explanation">
              <span class="explanation-symbol" aria-hidden="true">ⓘ</span>

              <div>
                <h4>Explanation</h4>
                <p class="explanation">{{ question.explanation }}</p>
              </div>
            </div>
          </article>
        </div>
      </section>
    </section>

    <section
      v-if="isPlaying"
      class="assigned-play"
      @copy.prevent
      @dragstart.prevent
    >
      <header class="play-hero">
        <div>
          <p class="eyebrow">ASSIGNED QUIZ</p>
          <h1>{{ activeAttempt.quiz_title }}</h1>
          <p>Select your answers, then submit when you're ready.</p>
        </div>

        <div class="play-answered">
          <div>
            <strong>{{ answeredCount }}</strong>
            / {{ activeAttempt.total_questions }}
          </div>
          <span>Answered</span>
        </div>
      </header>

      <section class="play-meta" aria-label="Attempt information">
        <span class="play-attempt">
          Attempt {{ activeAttempt.attempt_number }} /
          {{ activeAttempt.max_attempts }}
        </span>
        <p class="play-save-status" role="status">
          {{ saveMessage || "Answers save automatically." }}
        </p>
        <strong class="play-timer">Time left · {{ timerLabel }}</strong>
      </section>

      <p v-if="errorMessage" class="play-alert error" role="alert">
        {{ errorMessage }}
      </p>
      <p v-if="remainingSeconds === 0" class="play-alert error">
        Time expired. Only previously saved answers will count. If submission
        failed, retry below.
      </p>

      <div class="play-questions" tabindex="0" aria-label="Quiz questions">
        <fieldset
          v-for="(question, index) in activeAttempt.questions"
          :key="question.id"
          class="play-question"
          :disabled="(actionBusy && !savingAnswers) || remainingSeconds === 0"
        >
          <legend class="play-sr-only">
            Question {{ index + 1 }}. {{ question.question_text }}
          </legend>
          <div class="play-question-title" aria-hidden="true">
            <span>{{ index + 1 }}</span>
            <div>
              <p>QUESTION {{ index + 1 }}</p>
              <h2>{{ question.question_text }}</h2>
            </div>
          </div>

          <div class="play-options">
            <label
              v-for="option in ['A', 'B', 'C', 'D']"
              :key="option"
              class="play-option"
              :class="{ selected: answers[question.id] === option }"
            >
              <input
                v-model="answers[question.id]"
                class="play-sr-only"
                type="radio"
                :name="`question-${activeAttempt.id}-${question.id}`"
                :value="option"
                @change="answerChanged"
              />
              <span class="play-option-key">{{ option }}</span>
              <span class="play-option-text">
                {{ question[`option_${option.toLowerCase()}`] }}
              </span>
              <span class="play-check" aria-hidden="true">✓</span>
            </label>
          </div>
        </fieldset>
      </div>

      <footer class="play-submit">
        <p>
          {{ answeredCount }} of {{ activeAttempt.total_questions }} questions
          answered
        </p>

        <div
          class="play-progress"
          role="progressbar"
          aria-label="Questions answered"
          :aria-valuenow="answeredCount"
          :aria-valuemin="0"
          :aria-valuemax="activeAttempt.total_questions || 1"
        >
          <span :style="{ width: `${answerProgress}%` }"></span>
        </div>

        <div class="play-submit-actions">
          <button
            v-if="needsSave && !actionBusy && remainingSeconds > 0"
            type="button"
            @click="sendAnswers()"
          >
            Retry saving answers
          </button>
          <button
            type="button"
            class="play-submit-button"
            :class="{ 'is-saving': savingAnswers }"
            :disabled="actionBusy || confirmationBusy"
            @click="submitQuiz"
          >
            {{ actionBusy && !savingAnswers ? "Submitting..." : "Submit quiz" }}
            <span aria-hidden="true">→</span>
          </button>
        </div>
      </footer>
    </section>

    <p
      v-if="
        isListScreen && !loading && !errorMessage && assignments.length === 0
      "
      class="description"
    >
      {{
        props.historyView
          ? "No removed quizzes on this page."
          : "No assigned quizzes on this page."
      }}
    </p>

    <div v-if="isListScreen" class="assignment-list">
      <div class="quiz-list-heading">
        <h2>
          {{
            props.historyView ? "Your quiz history" : "Your assigned quizzes"
          }}
        </h2>

        <small>{{ assignments.length }} loaded</small>
      </div>

      <p
        v-if="loading && !assignments.length"
        class="description"
        role="status"
      >
        Loading quizzes...
      </p>

      <article
        v-for="assignment in assignmentCards"
        :key="assignment.id"
        class="assignment-card quiz-summary-card"
      >
        <div class="heading-row quiz-card-heading">
          <div class="quiz-title-group">
            <span class="quiz-symbol" aria-hidden="true">☷</span>

            <div>
              <h2>{{ assignment.quiz_title }}</h2>
              <p class="description">
                {{ assignment.classroom_name }} ·
                {{ assignment.teacher_name }}
              </p>
            </div>
          </div>

          <span class="badge" :class="assignment.statusClass">
            {{ assignment.status }}
          </span>
        </div>

        <dl class="quiz-metrics">
          <div>
            <dt>Questions</dt>
            <dd>{{ assignment.question_count }}</dd>
          </div>

          <div>
            <dt>Time limit</dt>
            <dd>{{ assignment.time_limit_minutes }} minutes</dd>
          </div>

          <div>
            <dt>Allowed attempts</dt>
            <dd>{{ assignment.max_attempts }}</dd>
          </div>

          <div>
            <dt>Language</dt>
            <dd>{{ assignment.response_language }}</dd>
          </div>
        </dl>

        <dl class="quiz-schedule">
          <div>
            <dt>Available from</dt>
            <dd>{{ formatDate(assignment.available_at) }}</dd>
          </div>

          <div>
            <dt>Deadline</dt>
            <dd>{{ formatDate(assignment.deadline_at) }}</dd>
          </div>

          <div>
            <dt>Review available from</dt>
            <dd>{{ formatDate(assignment.review_at) }}</dd>
          </div>
        </dl>

        <footer class="quiz-card-footer">
          <p class="quiz-status-note">
            {{
              assignment.status === "Closed"
                ? "This quiz is closed."
                : assignment.status === "Upcoming"
                  ? "This quiz has not opened yet."
                  : "Ready when you are."
            }}
          </p>

          <div class="assignment-actions">
            <button
              type="button"
              :disabled="
                loading ||
                actionBusy ||
                historyLoading ||
                reviewLoading ||
                Boolean(activeAttempt) ||
                assignment.status !== 'Available'
              "
              @click="openQuizPage(assignment)"
            >
              Start / resume quiz
            </button>

            <button
              type="button"
              :disabled="historyLoading || actionBusy || reviewLoading"
              @click="openAttemptsPage(assignment)"
            >
              {{
                historyLoading && historyAssignmentId === assignment.id
                  ? "Loading attempts..."
                  : "My attempts"
              }}
            </button>

            <button
              v-if="!props.historyView"
              type="button"
              class="remove-button remove-assignment-button"
              :disabled="
                assignment.can_remove !== true ||
                loading ||
                actionBusy ||
                confirmationBusy ||
                historyLoading ||
                reviewLoading ||
                Boolean(activeAttempt)
              "
              :title="
                assignment.can_remove === true
                  ? 'Move this quiz to History'
                  : 'Submit at least one attempt before removing this quiz'
              "
              @click="removeAssignment(assignment)"
            >
              Remove
            </button>
          </div>
        </footer>
      </article>

      <div v-if="hasMore" class="quiz-load-more">
        <button
          type="button"
          :disabled="loading || actionBusy || confirmationBusy"
          @click="loadAssignments(page + 1, true)"
        >
          {{ loading ? "Loading..." : "Load more quizzes" }}
        </button>
      </div>
    </div>

    <section
      v-if="props.screen === 'attempts' && historyAssignmentId && !result"
      class="attempts-workspace"
    >
      <h2>Your attempts</h2>

      <p v-if="historyLoading" class="description" role="status">
        Loading attempts...
      </p>

      <p v-else-if="attemptHistory.length === 0" class="attempt-empty">
        You have not attempted this assignment yet.
      </p>

      <div v-else class="attempt-card-list">
        <article
          v-for="attempt in attemptHistory"
          :key="attempt.id"
          class="attempt-history-card"
        >
          <header class="heading-row attempt-card-top">
            <div class="attempt-card-title">
              <span class="attempt-card-icon" aria-hidden="true">▤</span>
              <h3>Attempt {{ attempt.attempt_number }}</h3>
            </div>

            <span
              class="badge"
              :class="attempt.status === 'submitted' ? 'available' : 'upcoming'"
            >
              {{
                attempt.status === "submitted"
                  ? "Submitted"
                  : attempt.status === "expired"
                    ? "Expired — not submitted"
                    : "In progress"
              }}
            </span>
          </header>

          <template v-if="attempt.status === 'submitted'">
            <dl class="attempt-history-metrics">
              <div class="result-score-tile">
                <dt>Score</dt>
                <dd>{{ attempt.score }} / {{ attempt.total_questions }}</dd>
              </div>

              <div>
                <dt>Submitted</dt>
                <dd>{{ formatDate(attempt.submitted_at) }}</dd>
              </div>

              <div>
                <dt>Review available from</dt>
                <dd>{{ formatDate(attempt.review_at) }}</dd>
              </div>
            </dl>

            <footer class="attempt-card-footer">
              <button
                type="button"
                :disabled="
                  Boolean(activeAttempt) || actionBusy || reviewLoading
                "
                @click="openSavedResult(attempt)"
              >
                View result <span aria-hidden="true">→</span>
              </button>
            </footer>
          </template>

          <p v-else class="attempt-incomplete-note">
            {{
              attempt.status === "in_progress"
                ? "Use Start / resume quiz on the assignment card to continue."
                : "This attempt expired without a completed submission."
            }}
          </p>
        </article>
      </div>
    </section>
  </section>
</template>

<style scoped>
.assignments-page {
  display: grid;
  gap: 1.25rem;
  min-width: 0;
  color: var(--text-primary);
}

.heading-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
}

h1,
h2,
h3 {
  margin: 0;
  overflow-wrap: anywhere;
}

h1 {
  font-size: clamp(1.6rem, 4vw, 2.3rem);
}

h2 {
  font-size: 1.2rem;
}

h3 {
  font-size: 1rem;
  line-height: 1.6;
}

.eyebrow {
  color: var(--accent-color);
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.1em;
}

.description,
dt {
  color: var(--text-secondary);
  line-height: 1.6;
}

.notice,
.assignment-card {
  padding: 1.25rem;
  border: 1px solid var(--border-color);
  border-radius: 1rem;
  background: var(--surface-color);
}

.notice {
  margin: 0;
  color: var(--text-secondary);
  line-height: 1.6;
}

.assignment-list {
  display: grid;
  gap: 1rem;
}

.assignment-card {
  min-width: 0;
}

.assignment-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-top: 1.25rem;
}

dl {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
  margin: 1rem 0 0;
}

dt {
  font-size: 0.85rem;
}

dd {
  margin: 0.3rem 0 0;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.badge {
  padding: 0.4rem 0.75rem;
  border-radius: 0.5rem;
  font-size: 0.85rem;
  font-weight: 700;
}

.upcoming {
  color: var(--accent-color);
  background: var(--nav-hover);
}

.available {
  color: #166534;
  background: #dcfce7;
}

.closed {
  color: #991b1b;
  background: #fee2e2;
}

button {
  padding: 0.75rem 1rem;
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  color: var(--accent-color);
  background: var(--surface-color);
  font: inherit;
  font-weight: 700;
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

button:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

.error {
  color: #dc2626;
  line-height: 1.6;
}

.review-list {
  display: grid;
  gap: 1rem;
  margin-top: 1.25rem;
}

.review-question {
  min-width: 0;
  padding: 1rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
  background: var(--page-background);
  overflow-wrap: anywhere;
}

.review-options {
  display: grid;
  gap: 0.75rem;
  padding-left: 1.25rem;
  line-height: 1.6;
}

.explanation {
  white-space: pre-wrap;
  line-height: 1.7;
}

@media (max-width: 540px) {
  dl {
    grid-template-columns: 1fr;
  }
}

@media (prefers-reduced-motion: reduce) {
  button {
    transition: none;
  }
}
.history-link {
  padding: 0.75rem 1rem;
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  color: var(--accent-color);
  background: var(--surface-color);
  font-weight: 700;
  text-decoration: none;
}

.history-link:hover {
  background: var(--nav-hover);
}

.history-link:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}
.remove-button {
  color: #dc2626;
}

.remove-button:hover:not(:disabled) {
  background: #fee2e2;
}
.header-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-left: auto;
}
.header-actions .history-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin: 0;
  padding: 0.75rem 1rem;
  box-sizing: border-box;
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  background: var(--page-background);
  color: var(--accent-color);
  font: inherit;
  font-weight: 700;
  text-decoration: none;
  cursor: pointer;
  transition:
    transform 0.2s ease,
    background-color 0.2s ease;
}

.header-actions .history-link:hover {
  background: var(--nav-hover);
  color: var(--accent-color);
  text-decoration: none;
  transform: translateY(-2px);
}

.header-actions .history-link:active {
  transform: scale(0.98);
}

.header-actions .history-link:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

@media (prefers-reduced-motion: reduce) {
  .header-actions .history-link {
    transition: none;
  }
}
button,
.header-actions .history-link {
  padding: 0.7rem 1rem;
  border: 0;
  border-radius: 8px;
  background: #4f46e5;
  color: #fff;
  font: inherit;
  text-decoration: none;
  cursor: pointer;
  transition:
    transform 0.2s ease,
    background-color 0.2s ease;
}

button:hover:not(:disabled),
.header-actions .history-link:hover {
  background: #4338ca;
  color: #fff;
  text-decoration: none;
  transform: translateY(-2px);
}

button:active:not(:disabled),
.header-actions .history-link:active {
  transform: scale(0.98);
}

button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

button.remove-button {
  background: #dc2626;
  color: #fff;
}

button.remove-button:hover:not(:disabled) {
  background: #b91c1c;
}

@media (prefers-reduced-motion: reduce) {
  button,
  .header-actions .history-link {
    transition: none;
  }
}

.assignments-page button,
.assignments-page .history-link {
  border: 1px solid transparent;
  border-radius: 0.65rem;
  padding: 0.75rem 1rem;
  background: #2450db;
  color: #fff;
  font: inherit;
  font-weight: 700;
  text-decoration: none;
  cursor: pointer;
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.assignments-page button:hover:not(:disabled),
.assignments-page .history-link:hover {
  background: #1d3fb8;
  color: #fff;
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.assignments-page button:active:not(:disabled),
.assignments-page .history-link:active {
  transform: scale(0.98);
}

.assignments-page button:focus-visible,
.assignments-page .history-link:focus-visible {
  outline: 2px solid #2450db;
  outline-offset: 3px;
}

.assignments-page button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.assignments-page button.remove-assignment-button {
  border-color: #dc2626;
  background: transparent;
  color: #dc2626;
}

.assignments-page button.remove-assignment-button:hover:not(:disabled) {
  background: rgb(220 38 38 / 10%);
  color: #dc2626;
  box-shadow: 0 0.6rem 1rem rgb(220 38 38 / 20%);
  transform: translateY(-2px);
}

.assignments-page button.remove-assignment-button:focus-visible {
  outline-color: #dc2626;
}
.quiz-no-copy {
  -webkit-user-select: none;
  user-select: none;
}
/* Shudhu assignment list/history screen-er design */
.assignments-list-page {
  font-family: system-ui, sans-serif;
}

.assignments-list-page .assignment-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  column-gap: 1.5rem;
  row-gap: 0.85rem;
  padding: 1.25rem 1.5rem;
  border: 1px solid #1268ef;
  border-radius: 1.2rem;
  background: linear-gradient(110deg, #0646f5, #168cf7);
}

.assignment-hero-copy {
  grid-column: 1;
  grid-row: 1;
  min-width: 0;
}

.assignments-list-page .assignment-hero .eyebrow {
  margin: 0 0 0.5rem;
  color: #facc15;
}

.assignments-list-page .assignment-hero h1 {
  color: #facc15;
  font-size: clamp(1.5rem, 2.5vw, 2rem);
  line-height: 1.25;
}

.assignments-list-page .assignment-hero .description {
  margin: 0.5rem 0 0;
  color: #fff;
  font-size: 0.9rem;
}

.assignments-list-page .assignment-hero .header-actions {
  grid-column: 1;
  grid-row: 2;
  margin-left: 0;
  gap: 0.65rem;
}

.assignments-list-page .assignment-hero .header-actions button,
.assignments-list-page .assignment-hero .history-link {
  padding: 0.55rem 0.85rem;
  border-color: #dbe5ff;
  background: #fff;
  color: #1d4ed8;
}

.assignments-list-page
  .assignment-hero
  .header-actions
  button:hover:not(:disabled),
.assignments-list-page .assignment-hero .history-link:hover {
  background: #eaf0ff;
  color: #1e40af;
}

.quiz-hero-art {
  display: block;
  grid-column: 2;
  grid-row: 1 / 3;
  width: 11rem;
  height: 10rem;
  align-self: center;
}

.assignments-list-page > .notice {
  padding: 0.65rem 1rem;
  background: var(--nav-hover);
  font-size: 0.8rem;
}

.quiz-list-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.quiz-list-heading h2 {
  font-size: 1.2rem;
}

.quiz-list-heading small {
  color: var(--text-secondary);
}

.quiz-title-group {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  min-width: 0;
}

.quiz-title-group > div {
  min-width: 0;
}

.quiz-title-group .description {
  margin: 0.25rem 0 0;
  font-size: 0.85rem;
}

.quiz-symbol {
  display: grid;
  place-items: center;
  width: 3rem;
  height: 3rem;
  flex-shrink: 0;
  border-radius: 0.75rem;
  background: var(--nav-hover);
  color: var(--accent-color);
  font-size: 2rem;
}

.quiz-summary-card .quiz-metrics {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.75rem;
  margin-top: 1rem;
}

.quiz-metrics > div {
  min-width: 0;
  padding: 0.75rem 0.85rem;
  border-radius: 0.75rem;
  background: var(--nav-hover);
}

.quiz-metrics dd {
  font-size: 1.05rem;
}

.quiz-summary-card .quiz-schedule {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1rem;
  margin-top: 1rem;
  padding-block: 0.85rem;
  border-top: 1px solid var(--border-color);
  border-bottom: 1px solid var(--border-color);
}

.quiz-schedule > div {
  min-width: 0;
}

.quiz-schedule dd {
  font-size: 0.85rem;
}

.quiz-card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-top: 0.85rem;
}

.quiz-status-note {
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.8rem;
}

.quiz-card-footer .assignment-actions {
  margin-top: 0;
  gap: 0.55rem;
}

.quiz-card-footer .assignment-actions button {
  padding: 0.55rem 0.75rem;
  font-size: 0.8rem;
}

.quiz-load-more {
  display: flex;
  justify-content: center;
  padding-block: 0.4rem;
}

/* Desktop: outer page fixed, quiz list scrollable */
@media (min-width: 1100px) {
  :global(.has-sidebar:has(.assignments-list-page) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.assignments-list-page) .app-topbar) {
    position: relative;
    flex-shrink: 0;
    margin-bottom: 0.6rem;
  }

  :global(.has-sidebar:has(.assignments-list-page) .page-transition-wrapper) {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .assignments-list-page {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
    gap: 0.85rem;
  }

  .assignments-list-page > :not(.assignment-list) {
    flex-shrink: 0;
  }

  .assignments-list-page .assignment-list {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    align-content: start;
    padding: 0.35rem;
  }
}

@media (min-width: 1100px) and (max-height: 780px) {
  .assignments-list-page .assignment-hero {
    padding: 0.85rem 1.1rem;
    row-gap: 0.55rem;
  }

  .quiz-hero-art {
    width: 8rem;
    height: 7rem;
  }
}

@media (max-width: 700px) {
  .assignments-list-page .assignment-hero {
    grid-template-columns: minmax(0, 1fr);
    padding: 1rem;
  }

  .quiz-hero-art {
    display: none;
  }

  .quiz-summary-card .quiz-metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .quiz-summary-card .quiz-schedule {
    grid-template-columns: minmax(0, 1fr);
  }
}
/* Attempts, submitted result and answer review */

.attempt-flow-page {
  width: 100%;
  max-width: 90rem;
  margin-inline: auto;
  gap: 1rem;
  font-family: system-ui, sans-serif;
}

.attempt-flow-page,
.attempt-flow-page *,
.attempt-flow-page *::before,
.attempt-flow-page *::after {
  box-sizing: border-box;
}

.attempt-flow-hero {
  flex-wrap: nowrap;
  padding: 1.1rem 1.5rem;
  border: 1px solid #1268ef;
  border-radius: 1.2rem;
  background: linear-gradient(110deg, #0646f5, #168cf7);
}

.attempt-hero-copy {
  min-width: 0;
}

.attempt-flow-hero .eyebrow {
  margin: 0 0 0.6rem;
  color: #facc15;
}

.attempt-flow-hero h1 {
  color: #facc15;
  font-size: clamp(1.65rem, 2.8vw, 2.4rem);
  line-height: 1.25;
}

.attempt-hero-description {
  margin: 0.75rem 0 0;
  color: #fff;
  font-size: 0.9rem;
  line-height: 1.6;
}

.attempt-hero-art {
  display: block;
  flex: 0 0 auto;
  width: 9.375rem;
  height: 8.125rem;
}

.attempt-hero-score {
  display: grid;
  gap: 0.25rem;
  justify-items: center;
  flex: 0 0 auto;
  padding: 1rem 1.4rem;
  border: 1px solid rgb(255 255 255 / 65%);
  border-radius: 1rem;
  background: #eaf3ff;
  color: #172554;
}

.attempt-hero-score strong {
  font-size: 2rem;
  line-height: 1.2;
}

.attempt-hero-score > span {
  color: #475569;
  font-size: 0.8rem;
}

.attempts-workspace,
.attempt-result-workspace {
  min-width: 0;
}

.attempts-workspace > h2 {
  margin-bottom: 0.85rem;
  font-size: 1.3rem;
}

.attempt-card-list {
  display: grid;
  align-content: start;
  gap: 1rem;
  padding: 0.25rem;
}

.attempt-history-card,
.result-summary-panel,
.answer-review-panel {
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 1.1rem;
  background: var(--surface-color);
  box-shadow: 0 0.4rem 1rem rgb(29 78 216 / 5%);
}

.attempt-card-top {
  padding: 0.85rem 1rem;
  border-bottom: 1px solid var(--border-color);
  border-radius: 1.1rem 1.1rem 0 0;
  background: var(--nav-hover);
}

.attempt-card-title {
  display: flex;
  align-items: center;
  gap: 0.7rem;
}

.attempt-card-icon {
  display: grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  border-radius: 0.6rem;
  background: var(--surface-color);
  color: var(--accent-color);
  font-size: 1.3rem;
}

.attempt-flow-page .badge {
  flex-shrink: 0;
  font-size: 0.72rem;
}

.attempt-history-metrics,
.attempt-result-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.85rem;
}

.attempt-history-metrics {
  margin: 0;
  padding: 1rem;
}

.attempt-result-metrics {
  margin-top: 1rem;
}

.attempt-history-metrics > div,
.attempt-result-metrics > div {
  min-width: 0;
  padding: 0.85rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
  background: var(--page-background);
}

.attempt-history-metrics dt,
.attempt-result-metrics dt,
.review-answer-summary dt {
  font-size: 0.75rem;
}

.attempt-history-metrics dd,
.attempt-result-metrics dd {
  font-size: 0.9rem;
  line-height: 1.6;
}

.result-score-tile dd {
  color: var(--accent-color);
  font-size: 1.6rem;
  font-weight: 850;
}

.attempt-card-footer {
  display: flex;
  justify-content: flex-end;
  padding: 0 1rem 1rem;
}

.attempt-flow-page button {
  font-size: 0.82rem;
}

.attempt-empty,
.attempt-incomplete-note {
  margin: 0;
  padding: 1rem;
  color: var(--text-secondary);
  font-size: 0.85rem;
  line-height: 1.7;
}

.attempt-empty {
  border: 1px dashed var(--border-color);
  border-radius: 0.85rem;
  background: var(--surface-color);
}

.result-summary-panel {
  padding: 1.25rem;
}

.result-status-note {
  margin: 1rem 0 0;
  padding: 0.8rem 1rem;
  border-radius: 0.75rem;
  background: var(--nav-hover);
  color: var(--text-primary);
  font-size: 0.85rem;
  line-height: 1.6;
}

.result-summary-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
  margin-top: 1rem;
}

.result-summary-footer .description {
  flex: 1 1 18rem;
  margin: 0;
  font-size: 0.8rem;
}

.result-summary-footer button {
  flex-shrink: 0;
}

.answer-review-panel {
  padding: 1rem;
}

.review-panel-heading {
  margin-bottom: 0.8rem;
}

.review-panel-heading h2 {
  font-size: 1.25rem;
}

.review-panel-heading .description {
  margin: 0.35rem 0 0;
  font-size: 0.8rem;
}

.answer-review-list {
  margin-top: 0;
  padding: 0.25rem;
}

.answer-review-card {
  padding: 1rem;
  border-radius: 0.95rem;
  background: var(--surface-color);
}

.review-question-heading {
  align-items: flex-start;
  flex-wrap: nowrap;
}

.review-question-title {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  min-width: 0;
}

.review-question-title h3 {
  font-size: 0.95rem;
}

.review-question-number {
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  width: 2rem;
  height: 2rem;
  border-radius: 0.6rem;
  background: #2450db;
  color: #fff;
  font-weight: 800;
}

.answer-review-card .review-options {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.7rem;
  margin: 1rem 0;
  padding: 0;
  list-style: none;
}

.review-options > li {
  display: flex;
  align-items: flex-start;
  gap: 0.65rem;
  min-width: 0;
  padding: 0.75rem;
  border: 1px solid var(--border-color);
  border-radius: 0.75rem;
  background: var(--page-background);
  font-size: 0.82rem;
}

.review-option-key {
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  width: 1.7rem;
  height: 1.7rem;
  border-radius: 50%;
  background: var(--nav-hover);
  color: var(--accent-color);
  font-weight: 800;
}

.review-option-copy {
  min-width: 0;
}

.review-option-labels {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-top: 0.4rem;
}

.review-option-labels small {
  padding: 0.15rem 0.45rem;
  border-radius: 99px;
  background: rgb(255 255 255 / 65%);
  font-size: 0.65rem;
  font-weight: 750;
}

.review-options > .review-option-correct {
  border-color: #86c99a;
  background: #ecfdf3;
  color: #166534;
}

.review-options > .review-option-wrong {
  border-color: #f2aaaa;
  background: #fff1f2;
  color: #991b1b;
}

.review-answer-summary {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
  margin: 0;
  padding: 0.75rem;
  border: 1px solid var(--border-color);
  border-radius: 0.75rem;
  background: var(--page-background);
}

.review-answer-summary dd {
  font-size: 0.95rem;
}

.review-explanation {
  display: flex;
  align-items: flex-start;
  gap: 0.65rem;
  margin-top: 0.85rem;
  padding: 0.85rem;
  border-radius: 0.8rem;
  background: var(--nav-hover);
}

.explanation-symbol {
  flex-shrink: 0;
  color: var(--accent-color);
  font-size: 1.2rem;
}

.review-explanation > div {
  min-width: 0;
}

.review-explanation h4 {
  margin: 0;
  color: var(--accent-color);
  font-size: 0.85rem;
}

.review-explanation .explanation {
  margin: 0.35rem 0 0;
  color: var(--text-primary);
  font-size: 0.82rem;
}

.answer-review-list:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

/* Desktop: long attempts/reviews scroll inside their panels */

@media (min-width: 1100px) {
  :global(.has-sidebar:has(.attempt-flow-page) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.attempt-flow-page) .app-topbar) {
    position: relative;
    flex-shrink: 0;
    margin-bottom: 0.65rem;
  }

  :global(.has-sidebar:has(.attempt-flow-page) .page-transition-wrapper) {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .attempt-flow-page {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .attempt-flow-page > .attempt-flow-hero,
  .attempt-flow-page > p {
    flex-shrink: 0;
  }

  .attempts-workspace {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .attempts-workspace > h2 {
    flex-shrink: 0;
  }

  .attempt-card-list {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
  }

  .attempt-result-workspace {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .result-summary-panel {
    min-height: 0;
    overflow-y: auto;
  }

  .answer-review-panel {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .review-panel-heading {
    flex-shrink: 0;
  }

  .answer-review-list {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
  }
}

@media (min-width: 1100px) and (max-height: 780px) {
  .attempt-flow-hero {
    padding: 0.85rem 1.15rem;
  }

  .attempt-hero-art {
    width: 7rem;
    height: 6rem;
  }

  .attempt-hero-score {
    padding: 0.75rem 1rem;
  }
}

@media (max-width: 700px) {
  .attempt-history-metrics,
  .attempt-result-metrics {
    grid-template-columns: minmax(0, 1fr);
  }

  .answer-review-card .review-options {
    grid-template-columns: minmax(0, 1fr);
  }

  .attempt-flow-hero {
    padding: 1.15rem;
  }

  .attempt-hero-art {
    display: none;
  }

  .attempt-hero-score {
    padding: 0.7rem;
  }

  .attempt-hero-score strong {
    font-size: 1.4rem;
  }

  .review-question-heading {
    flex-wrap: wrap;
  }
}

.assigned-play,
.play-questions,
.play-options {
  display: grid;
  min-width: 0;
  gap: 0.85rem;
}

.play-hero,
.play-meta,
.play-submit {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  min-width: 0;
  padding: 0.85rem 1rem;
  border: 1px solid var(--border-color);
  border-radius: 1.1rem;
  background: var(--surface-color);
}

.play-hero {
  padding: 1.25rem 1.5rem;
  border-color: #1268ef;
  background:
    radial-gradient(
      ellipse at 100% 0%,
      rgb(255 255 255 / 12%),
      transparent 60%
    ),
    linear-gradient(110deg, #0646f5, #168cf7);
  color: #fff;
}

.play-hero .eyebrow,
.play-hero h1 {
  color: #facc15;
}

.play-hero h1 {
  margin: 0.35rem 0 0.6rem;
  font-size: clamp(1.5rem, 2.6vw, 2.2rem);
}

.play-hero p,
.play-meta p,
.play-alert,
.play-submit p {
  margin: 0;
}

.play-answered {
  display: grid;
  flex: 0 0 auto;
  justify-items: center;
  min-width: 8rem;
  padding: 0.85rem 1rem;
  border: 1px solid rgb(255 255 255 / 55%);
  border-radius: 0.9rem;
  background: #eaf3ff;
  color: #172554;
  font-weight: 800;
}

.play-answered strong {
  font-size: 1.65rem;
  font-variant-numeric: tabular-nums;
}

.play-answered span {
  color: #2450db;
  font-size: 0.65rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.play-meta {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  font-size: 0.8rem;
}

.play-attempt {
  padding: 0.35rem 0.65rem;
  border-radius: 0.55rem;
  background: var(--nav-hover);
  color: var(--accent-color);
  font-weight: 800;
}

.play-save-status {
  color: var(--text-secondary);
  overflow-wrap: anywhere;
}

.play-timer {
  color: var(--accent-color);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.play-alert {
  padding-inline: 0.65rem;
}

.play-questions {
  align-content: start;
  min-height: 0;
  padding: 0.75rem;
  border: 1px solid var(--border-color);
  border-radius: 1.1rem;
  background: var(--page-background);
}

.play-question {
  position: relative;
  min-width: 0;
  margin: 0;
  padding: 1.15rem;
  border: 1px solid var(--border-color);
  border-radius: 1.1rem;
  background: var(--surface-color);
  box-shadow: 0 0.3rem 0.8rem rgb(29 78 216 / 5%);
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.play-question-title {
  display: flex;
  align-items: flex-start;
  gap: 0.8rem;
  margin-bottom: 1rem;
}

.play-question-title > span {
  display: grid;
  flex: 0 0 auto;
  width: 2.3rem;
  height: 2.3rem;
  place-items: center;
  border-radius: 0.75rem;
  background: var(--accent-color);
  color: #fff;
  font-size: 0.86rem;
  font-weight: 900;
}

.play-question-title > div {
  min-width: 0;
}

.play-question-title p {
  margin: 0;
  color: var(--accent-color);
  font-size: 0.66rem;
  font-weight: 850;
  letter-spacing: 0.1em;
}

.play-question-title h2 {
  margin: 0.35rem 0 0;
  font-size: 1.05rem;
  line-height: 1.5;
  white-space: pre-wrap;
}

.play-options {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
}

.play-option {
  position: relative;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.75rem;
  min-width: 0;
  min-height: 4rem;
  padding: 0.85rem;
  box-sizing: border-box;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
  background: var(--page-background);
  cursor: pointer;
  transition:
    border-color 0.18s ease,
    background-color 0.18s ease,
    transform 0.18s ease,
    box-shadow 0.18s ease;
}

.play-option.selected {
  border-color: var(--accent-color);
  background: var(--nav-hover);
  box-shadow: 0 0 0 3px rgb(29 78 216 / 10%);
}

.play-question:disabled .play-option {
  cursor: not-allowed;
}

.play-option:focus-within,
.play-questions:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

.play-sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  border: 0;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}

.play-option-key {
  display: grid;
  width: 2rem;
  height: 2rem;
  place-items: center;
  border: 1px solid var(--border-color);
  border-radius: 50%;
  background: var(--surface-color);
  color: var(--text-secondary);
  font-size: 0.82rem;
  font-weight: 900;
  transition:
    border-color 0.18s ease,
    background-color 0.18s ease,
    color 0.18s ease;
}

.play-option.selected .play-option-key {
  border-color: var(--accent-color);
  background: var(--accent-color);
  color: #fff;
}

.play-option-text {
  font-size: 0.88rem;
  line-height: 1.5;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.play-check {
  opacity: 0;
  color: var(--accent-color);
  font-weight: 900;
  transform: scale(0.7);
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}

.play-option.selected .play-check {
  opacity: 1;
  transform: scale(1);
}

.play-submit p {
  font-size: 0.82rem;
  font-weight: 700;
}

.play-progress {
  flex: 1;
  min-width: 3rem;
  height: 0.5rem;
  overflow: hidden;
  border-radius: 99px;
  background: var(--nav-hover);
}

.play-progress span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #2450db, #60a5fa);
  transition: width 0.18s ease;
}

.play-submit-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
}

.play-submit button {
  padding: 0.7rem 1rem;
  font-size: 0.82rem;
}

.assignments-page .play-submit-button.is-saving:disabled {
  opacity: 1;
  cursor: wait;
}

.play-question:not(:disabled):hover {
  border-color: color-mix(
    in srgb,
    var(--accent-color) 55%,
    var(--border-color)
  );
  box-shadow: 0 0.9rem 1.8rem rgb(15 23 42 / 10%);
  transform: translateY(-2px);
}

.play-question:not(:disabled) .play-option:hover {
  border-color: var(--accent-color);
  transform: translateX(3px);
}

@media (min-width: 1100px) {
  :global(.has-sidebar:has(.assigned-play-page) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.assigned-play-page) .app-topbar) {
    position: relative;
    flex-shrink: 0;
    margin-bottom: 0.65rem;
  }

  :global(.has-sidebar:has(.assigned-play-page) .page-transition-wrapper),
  .assigned-play-page,
  .assigned-play {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .assigned-play > :not(.play-questions) {
    flex-shrink: 0;
  }

  .play-questions {
    flex: 1;
    overflow-y: auto;
    overscroll-behavior: contain;
  }
}

@media (max-width: 680px) {
  .play-hero {
    gap: 0.75rem;
    padding: 1rem;
  }

  .play-answered {
    min-width: 4rem;
    padding: 0.65rem;
  }

  .play-meta {
    grid-template-columns: minmax(0, 1fr) auto;
  }

  .play-attempt {
    justify-self: start;
  }

  .play-save-status {
    grid-row: 2;
    grid-column: 1 / -1;
  }

  .play-options {
    grid-template-columns: minmax(0, 1fr);
  }

  .play-submit {
    align-items: stretch;
    flex-direction: column;
  }

  .play-progress {
    flex: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .play-option-key,
  .play-check,
  .play-progress span {
    transition: none;
  }
}
</style>

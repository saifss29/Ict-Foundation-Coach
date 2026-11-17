<script setup>
import { computed, onMounted, ref } from "vue";
import { onBeforeRouteLeave, useRouter } from "vue-router";
import { useStore } from "vuex";
import { confirmAction } from "../services/confirm_dialog";

const props = defineProps({
  assignmentId: {
    type: String,
    default: "",
  },
});
const router = useRouter();
const store = useStore();

const assignments = ref([]);
const page = ref(1);
const hasMore = ref(false);
const busy = ref("");
const errorMessage = ref("");
const successMessage = ref("");

const activeAssignment = ref(null);
const submission = ref(null);
const canSubmit = ref(false);
const answerText = ref("");
const codeText = ref("");

const hasUnsavedAnswer = computed(
  () =>
    !submission.value &&
    Boolean(answerText.value.trim() || codeText.value.trim()),
);

async function canDiscardAnswer() {
  if (busy.value) return false;
  if (!hasUnsavedAnswer.value) return true;

  const assignment = activeAssignment.value;
  const token = store.state.auth.accessToken;

  busy.value = "confirmation";

  try {
    const accepted = await confirmAction({
      title: "Discard your unsent answer?",
      message:
        "Your unsent answer and code will be lost if you leave this task.",
      confirmText: "Discard and continue",
      cancelText: "Keep editing",
      variant: "warning",
    });

    return (
      accepted &&
      activeAssignment.value === assignment &&
      store.state.auth.accessToken === token
    );
  } finally {
    busy.value = "";
  }
}

onBeforeRouteLeave(async () => {
  if (!store.getters["auth/isAuthenticated"]) return true;

  return await canDiscardAnswer();
});
function validationMessage(value) {
  if (typeof value === "string") return value;

  if (value && typeof value === "object") {
    for (const child of Object.values(value)) {
      const message = validationMessage(child);
      if (message) return message;
    }
  }

  return "";
}

async function api(path, options = {}) {
  const response = await fetch(`http://127.0.0.1:5000${path}`, {
    ...options,
    headers: {
      ...options.headers,
      Authorization: `Bearer ${store.state.auth.accessToken}`,
    },
  });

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
    throw new Error(
      validationMessage(data.messages) ||
        data.error ||
        "Could not complete the request.",
    );
  }

  return data;
}

function formattedDate(value) {
  if (!value) return "Unavailable";

  return new Date(value).toLocaleString();
}

async function loadAssignments(nextPage = 1) {
  if (busy.value) return;

  busy.value = "list";
  errorMessage.value = "";

  try {
    const data = await api(`/api/learning-assignments?page=${nextPage}`);
    assignments.value = data.assignments;
    page.value = data.pagination.page;
    hasMore.value = data.pagination.has_more;
  } catch (error) {
    errorMessage.value =
      error instanceof Error ? error.message : "Could not load assignments.";
  } finally {
    busy.value = "";
  }
}

function goToTask(id) {
  if (busy.value) return;

  router.push({
    name: "student-learning-assignment-task",
    params: { assignmentId: String(id) },
  });
}
async function openAssignment(id) {
  if (busy.value) return;
  if (!(await canDiscardAnswer())) return;

  busy.value = "open";
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const data = await api(
      `/api/learning-assignments/${encodeURIComponent(id)}`,
    );

    activeAssignment.value = data.assignment;
    submission.value = data.submission;
    canSubmit.value = data.can_submit;
    answerText.value = "";
    codeText.value = "";
  } catch (error) {
    errorMessage.value =
      error instanceof Error ? error.message : "Could not open assignment.";
  } finally {
    busy.value = "";
  }
}

async function submitAnswer() {
  if (busy.value || !activeAssignment.value || !canSubmit.value) return;

  errorMessage.value = "";
  successMessage.value = "";

  if (!answerText.value.trim() && !codeText.value.trim()) {
    errorMessage.value = "Write an answer or paste your code.";
    return;
  }

  const assignment = activeAssignment.value;
  const token = store.state.auth.accessToken;

  busy.value = "submit";

  try {
    const accepted = await confirmAction({
      title: "Submit your answer?",
      message:
        "You can submit only once. Your answer and code cannot be edited after submission.",
      confirmText: "Submit answer",
      cancelText: "Keep editing",
      variant: "primary",
    });

    if (
      !accepted ||
      activeAssignment.value !== assignment ||
      store.state.auth.accessToken !== token ||
      !canSubmit.value ||
      submission.value
    ) {
      return;
    }
    const data = await api(
      `/api/learning-assignments/${encodeURIComponent(activeAssignment.value.id)}/submit`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          answer_text: answerText.value,
          code_text: codeText.value,
        }),
      },
    );

    submission.value = data.submission;
    canSubmit.value = false;
    answerText.value = "";
    codeText.value = "";
    successMessage.value =
      "Answer submitted. Teacher review-er jonno wait koro.";
  } catch (error) {
    errorMessage.value =
      error instanceof Error ? error.message : "Could not submit answer.";
  } finally {
    busy.value = "";
  }
}

onMounted(() => {
  if (props.assignmentId) {
    openAssignment(props.assignmentId);
  } else {
    loadAssignments();
  }
});
</script>

<template>
  <section
    class="learning-tasks"
    :class="{ 'learning-tasks--list': !props.assignmentId }"
    :aria-busy="Boolean(busy)"
  >
    <h2 v-if="!props.assignmentId" class="assignment-list-title">
      Your assignments
    </h2>

    <p v-if="!props.assignmentId" class="task-list-note">
      <span aria-hidden="true">ⓘ</span>
      Read the task instructions, submit your answer, and view your teacher’s
      feedback.
    </p>

    <p v-if="errorMessage" class="error" role="alert">
      {{ errorMessage }}
    </p>

    <p v-if="successMessage" class="success" role="status">
      {{ successMessage }}
    </p>

    <p v-if="busy" role="status">Please wait...</p>

    <p v-if="!props.assignmentId && !busy && assignments.length === 0">
      No written or practical assignments available.
    </p>

    <div v-if="!props.assignmentId" class="assignment-grid">
      <article
        v-for="assignment in assignments"
        :key="assignment.id"
        class="assignment-list-card"
      >
        <header class="assignment-card-header">
          <strong>{{ assignment.classroom_name }}</strong>

          <span class="assignment-type">
            {{ assignment.task_type === "practical" ? "Practical" : "Written" }}
          </span>
        </header>

        <h3>{{ assignment.title }}</h3>

        <dl class="assignment-metrics">
          <div class="assignment-metric">
            <dt>Deadline</dt>
            <dd>{{ formattedDate(assignment.deadline_at) }}</dd>
          </div>

          <div class="assignment-metric assignment-metric--marks">
            <dt>Total marks</dt>
            <dd>{{ assignment.total_marks }}</dd>
          </div>
        </dl>

        <footer class="assignment-card-footer">
          <button
            type="button"
            :disabled="Boolean(busy)"
            @click="goToTask(assignment.id)"
          >
            Open task
          </button>
        </footer>
      </article>
    </div>

    <nav
      v-if="!props.assignmentId"
      class="heading task-pagination"
      aria-label="Written and practical assignment pages"
    >
      <button
        type="button"
        :disabled="Boolean(busy) || page <= 1"
        @click="loadAssignments(page - 1)"
      >
        Previous
      </button>

      <span>Page {{ page }}</span>

      <button
        type="button"
        :disabled="Boolean(busy) || !hasMore"
        @click="loadAssignments(page + 1)"
      >
        Next
      </button>
    </nav>

    <button
      v-if="props.assignmentId && !activeAssignment"
      type="button"
      :disabled="Boolean(busy)"
      @click="router.push({ name: 'student-learning-assignments' })"
    >
      Back to Written &amp; Practical
    </button>

    <article v-if="activeAssignment" class="task-card task-detail">
      <header class="task-detail-hero">
        <div>
          <p class="task-eyebrow">
            {{
              activeAssignment.task_type === "practical"
                ? "PRACTICAL TASK"
                : "WRITTEN TASK"
            }}
          </p>
          <h1>{{ activeAssignment.title }}</h1>
          <p>Read the instructions and submit your response.</p>
        </div>

        <div class="task-marks">
          <svg class="task-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M6 3h8l4 4v14H6zM14 3v5h4M9 12h6m-6 4h6" />
          </svg>
          <div>
            <span>Total marks</span>
            <strong>{{ activeAssignment.total_marks }}</strong>
          </div>
        </div>
      </header>

      <div class="task-meta">
        <strong>{{ activeAssignment.teacher_name }}</strong>
        <span>
          <b>Available from</b>
          {{ formattedDate(activeAssignment.available_at) }}
        </span>
        <span>
          <b>Deadline</b>
          {{ formattedDate(activeAssignment.deadline_at) }}
        </span>

        <button
          type="button"
          class="task-back"
          :disabled="Boolean(busy)"
          @click="router.push({ name: 'student-learning-assignments' })"
        >
          ← Back to Written &amp; Practical
        </button>
      </div>

      <section class="task-instructions">
        <span class="task-instruction-icon">
          <svg class="task-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M6 3h8l4 4v14H6zM14 3v5h4M9 12h6m-6 4h6" />
          </svg>
        </span>
        <div>
          <h2>Task instructions</h2>
          <p class="instructions">{{ activeAssignment.instructions }}</p>
        </div>
      </section>
      <template v-if="submission">
        <h4>Your submission</h4>

        <p v-if="submission.answer_text" class="instructions">
          {{ submission.answer_text }}
        </p>

        <pre
          v-if="submission.code_text"
        ><code>{{ submission.code_text }}</code></pre>

        <p>Submitted: {{ formattedDate(submission.submitted_at) }}</p>

        <template v-if="submission.status === 'reviewed'">
          <h4>Teacher review</h4>

          <p>
            Marks: {{ submission.obtained_marks }} /
            {{ activeAssignment.total_marks }}
          </p>

          <p class="instructions">
            {{ submission.feedback || "No written feedback provided." }}
          </p>
        </template>

        <p v-else>Submitted. Teacher review pending.</p>

        <button
          type="button"
          :disabled="Boolean(busy)"
          @click="openAssignment(activeAssignment.id)"
        >
          Refresh review
        </button>
      </template>

      <form
        v-else-if="canSubmit"
        class="task-response"
        @submit.prevent="submitAnswer"
      >
        <fieldset :disabled="Boolean(busy)">
          <div class="task-editors">
            <label>
              Your answer
              <textarea
                v-model="answerText"
                @paste.prevent
                @drop.prevent
                rows="7"
                maxlength="20000"
                placeholder="Write your explanation here."
              ></textarea>
            </label>

            <label>
              Your code (optional)
              <textarea
                v-model="codeText"
                @paste.prevent
                @drop.prevent
                class="code-input"
                rows="7"
                maxlength="50000"
                spellcheck="false"
                placeholder="Enter your code here."
              ></textarea>
            </label>
          </div>

          <footer class="task-submit-bar">
            <p>
              <span class="task-info-icon" aria-hidden="true">i</span>
              Submit text, code, or both. You can’t edit after submitting.
            </p>

            <button type="submit">
              {{ busy === "submit" ? "Submitting..." : "Submit answer " }}
            </button>
          </footer>
        </fieldset>
      </form>

      <template v-else>
        <p>Submission has not opened yet, or the deadline has passed..</p>

        <button
          type="button"
          class="refresh-list"
          :disabled="Boolean(busy)"
          @click="openAssignment(activeAssignment.id)"
        >
          Refresh task
        </button>
      </template>
    </article>
  </section>
</template>

<style scoped>
.heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
}

.task-card {
  margin: 1rem 0;
  padding: 1.25rem;
  border: 1px solid #64748b55;
  border-radius: 12px;
}

h2,
h3 {
  margin-top: 0;
}

p {
  line-height: 1.6;
}

.instructions {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

fieldset {
  min-width: 0;
  padding: 0;
  margin: 0;
  border: 0;
}

label {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin: 1rem 0;
  font-weight: 600;
}

textarea {
  box-sizing: border-box;
  width: 100%;
  padding: 0.75rem;
  border: 1px solid #64748b88;
  border-radius: 8px;
  background: var(--input-bg, Canvas);
  color: var(--text-color, CanvasText);
  font: inherit;
  resize: vertical;
}

.code-input,
pre {
  font-family: monospace;
  tab-size: 4;
}

pre {
  padding: 1rem;
  overflow-x: auto;
  border: 1px solid #64748b55;
  border-radius: 8px;
  white-space: pre;
}

button {
  padding: 0.7rem 1rem;
  border: 0;
  border-radius: 8px;
  background: #4f46e5;
  color: white;
  font: inherit;
  cursor: pointer;
}

button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.error {
  color: #dc2626;
}

.success {
  color: #16a34a;
}
button {
  transition:
    transform 0.2s ease,
    background-color 0.2s ease;
}

button:hover:not(:disabled) {
  background: var(--accent-hover, #4338ca);
  transform: translateY(-2px);
}

button:active:not(:disabled) {
  transform: scale(0.98);
}

button.refresh-list {
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  background: var(--page-background);
  color: var(--accent-color);
  font-weight: 700;
}

button.refresh-list:hover:not(:disabled) {
  background: var(--nav-hover);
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
button.refresh-list {
  padding: 0.7rem 1rem;
  border: 0;
  border-radius: 8px;
  background: #4f46e5;
  color: #fff;
  font: inherit;
}

button.refresh-list:hover:not(:disabled) {
  background: #4338ca;
  transform: translateY(-2px);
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
/* List layout only; existing transitions remain */
.learning-tasks.task-list-screen {
  margin-top: 0;
  padding-top: 0;
  border-top: 0;
  min-width: 0;
  color: var(--text-primary);
  font-family: system-ui, sans-serif;
}

.task-list-screen *,
.task-list-screen *::before,
.task-list-screen *::after {
  box-sizing: border-box;
}

.task-list-screen .list-heading {
  margin-bottom: 0.75rem;
}

.list-heading h2 {
  margin: 0;
  font-size: 1.3rem;
}

.task-list-note {
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
  margin: 0 0 0.85rem;
  padding: 0.7rem 0.85rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
  background: var(--nav-hover);
  color: var(--text-secondary);
  font-size: 0.82rem;
  line-height: 1.6;
}

.task-list-note > span {
  color: var(--accent-color);
  font-weight: 800;
}

.task-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
  align-items: stretch;
}

.task-grid .task-summary-card {
  display: flex;
  flex-direction: column;
  min-width: 0;
  margin: 0;
  padding: 0.65rem;
  border: 1px solid var(--border-color);
  border-radius: 1.1rem;
  background: var(--surface-color);
  box-shadow: 0 0.35rem 0.85rem rgb(29 78 216 / 5%);
}

.task-card-top {
  display: flex;
  align-items: center;
  gap: 0.8rem;
  padding: 0.75rem 1rem;
  border-radius: 0.8rem;
  background: var(--nav-hover);
}

.task-type-icon {
  display: grid;
  place-items: center;
  min-width: 2.5rem;
  height: 2.5rem;
  padding-right: 0.8rem;
  border-right: 1px solid var(--border-color);
  color: var(--accent-color);
  font-size: 1.5rem;
  font-weight: 800;
}

.task-type-badge {
  padding: 0.35rem 0.65rem;
  border-radius: 99px;
  background: var(--surface-color);
  color: var(--accent-color);
  font-size: 0.8rem;
  font-weight: 800;
}

.task-card-body {
  flex: 1;
  min-width: 0;
  padding: 1rem 0.65rem;
}

.task-card-body h3 {
  margin: 0;
  color: var(--text-primary);
  font-size: 1.3rem;
  line-height: 1.35;
  overflow-wrap: anywhere;
}

.task-classroom {
  margin: 0.4rem 0 0;
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.task-meta {
  display: grid;
  grid-template-columns: minmax(0, 0.85fr) minmax(0, 1.35fr);
  gap: 0.75rem;
  margin: 1rem 0 0;
}

.task-meta > div {
  min-width: 0;
  padding: 0.75rem;
  border: 1px solid var(--border-color);
  border-radius: 0.75rem;
  background: var(--page-background);
}

.task-meta dt {
  color: var(--text-secondary);
  font-size: 0.75rem;
}

.task-meta dd {
  margin: 0.3rem 0 0;
  color: var(--text-primary);
  font-size: 0.85rem;
  font-weight: 750;
  line-height: 1.45;
  overflow-wrap: anywhere;
}

.task-card-footer {
  display: flex;
  justify-content: flex-end;
  margin-inline: 0.25rem;
  padding: 0.75rem 0.4rem 0.15rem;
  border-top: 1px solid var(--border-color);
}

.task-pagination {
  margin-top: 0.85rem;
}

@media (min-width: 1100px) {
  .learning-tasks.task-list-screen {
    display: flex;
    flex-direction: column;
    min-height: 0;
  }

  .task-list-screen > :not(.task-grid) {
    flex-shrink: 0;
  }

  .task-list-screen .task-grid {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    align-content: start;
    padding: 0.3rem;
  }
}

@media (max-width: 760px) {
  .task-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 420px) {
  .task-meta {
    grid-template-columns: minmax(0, 1fr);
  }
}
.learning-tasks.task-detail-mode {
  margin-top: 0;
  padding-top: 0;
  border-top: 0;
}

.task-card.task-detail {
  display: grid;
  gap: 0.9rem;
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
  background: transparent;
}

.task-detail-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
  padding: clamp(1rem, 2.5vw, 2rem);
  border-radius: 1.1rem;
  background:
    radial-gradient(ellipse at 85% 0%, rgb(255 255 255 / 14%), transparent 50%),
    linear-gradient(110deg, #0730c8, #078ff5);
  color: #fff;
}

.task-detail-hero h1,
.task-detail-hero p,
.task-instructions h2,
.task-instructions p,
.task-submit-bar p {
  margin: 0;
}

.task-detail-hero h1 {
  margin: 0.2rem 0 0.35rem;
  color: #facc15;
  font-size: clamp(1.8rem, 4vw, 2.8rem);
  line-height: 1.12;
  overflow-wrap: anywhere;
}

.task-eyebrow {
  color: #facc15;
  font-size: 0.8rem;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.task-marks {
  display: flex;
  align-items: center;
  gap: 0.9rem;
  padding: 0.85rem 1.25rem;
  border-radius: 0.9rem;
  background: #d7eeff;
  color: #15265b;
}

.task-marks strong {
  display: block;
  font-size: clamp(1.65rem, 3vw, 2.5rem);
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}

.task-icon {
  width: 1.65rem;
  height: 1.65rem;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.6;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.task-meta,
.task-instructions,
.task-editors,
.task-submit-bar {
  min-width: 0;
  border: 1px solid var(--border-color, #d6e0ff);
  border-radius: 0.95rem;
  background: var(--surface-color, #fff);
  box-shadow: 0 0.2rem 0.55rem rgb(30 64 175 / 7%);
}

.task-meta,
.task-submit-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.65rem 1rem;
  padding: 0.7rem 1rem;
}

.task-meta > span {
  padding-inline-start: 1rem;
  border-inline-start: 1px solid var(--border-color, #d6e0ff);
}

.task-meta b {
  margin-inline-end: 0.3rem;
}

.task-meta .task-back {
  margin-inline-start: auto;
  padding: 0.45rem 0.8rem;
  border-radius: 999px;
  background: var(--nav-hover, #e7eeff);
  color: var(--accent-color, #2450db);
  font-size: 0.85rem;
}

.task-meta .task-back:hover:not(:disabled) {
  background: #1d3fb8;
  color: #fff;
}

.task-instructions {
  display: flex;
  align-items: flex-start;
  gap: 0.9rem;
  padding: 1rem;
}

.task-instructions h2 {
  margin-bottom: 0.35rem;
  font-size: 1.15rem;
}

.task-instruction-icon,
.task-info-icon {
  display: inline-grid;
  flex-shrink: 0;
  place-items: center;
}

.task-instruction-icon {
  width: 2.65rem;
  height: 2.65rem;
  border-radius: 0.65rem;
  background: #2450db;
  color: #fff;
}

.task-response fieldset {
  display: grid;
  gap: 0.9rem;
}

.task-editors {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
  padding: 1rem;
}

.task-editors label {
  min-width: 0;
  margin: 0;
}

.task-editors textarea {
  min-height: 10rem;
  border-color: var(--border-color, #d6e0ff);
  border-radius: 0.75rem;
  background: var(--page-background, #f3f5fc);
  color: var(--text-primary, #172554);
  font-weight: 400;
}

.task-editors textarea:focus-visible {
  outline: 2px solid var(--accent-color, #2450db);
  outline-offset: 2px;
}

.task-submit-bar {
  justify-content: space-between;
}

.task-submit-bar p {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  color: var(--text-secondary, #475569);
  font-size: 0.9rem;
}

.task-info-icon {
  width: 1.45rem;
  height: 1.45rem;
  border: 2px solid currentColor;
  border-radius: 50%;
  color: var(--accent-color, #2450db);
  font-weight: 800;
}

@media (max-width: 720px) {
  .task-editors {
    grid-template-columns: minmax(0, 1fr);
  }

  .task-meta > span {
    flex-basis: 100%;
    padding-inline-start: 0;
    border-inline-start: 0;
  }

  .task-meta .task-back {
    margin-inline-start: 0;
  }

  .task-submit-bar button {
    width: 100%;
  }
}
.assignment-list-title {
  margin: 0 0 1.25rem;
  color: #17234e;
  font-size: clamp(1.35rem, 2vw, 1.75rem);
}

.assignment-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1.25rem;
  margin-bottom: 1.25rem;
}

.assignment-list-card {
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  min-width: 0;
  min-height: clamp(24rem, 52svh, 32rem);
  padding: 1rem;
  border: 1px solid #d5dfff;
  border-radius: 1.4rem;
  background: #fff;
  color: #17234e;
  box-shadow: 0 0.5rem 1.5rem rgb(36 80 219 / 5%);
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease;
}

.assignment-list-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 0.75rem 1.75rem rgb(36 80 219 / 10%);
}

.assignment-card-header,
.assignment-card-footer {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.85rem 1rem;
  border-radius: 1rem;
  background: #e8edfd;
}

.assignment-card-header {
  justify-content: space-between;
}

.assignment-card-header strong {
  overflow-wrap: anywhere;
}

.assignment-type {
  flex-shrink: 0;
  padding: 0.45rem 0.75rem;
  border-radius: 0.75rem;
  background: #ffefb8;
  color: #795000;
  font-weight: 700;
}

.assignment-list-card h3 {
  margin: 0 0.5rem;
  font-size: clamp(1.35rem, 2vw, 1.9rem);
  overflow-wrap: anywhere;
}

.assignment-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.85rem;
  margin: 0 0.5rem;
}

.assignment-metric {
  min-width: 0;
  padding: 0.95rem 1rem;
  border: 1px solid #d5dfff;
  border-radius: 1rem;
  background: #f3f5fe;
}

.assignment-metric dt {
  margin-bottom: 0.45rem;
  color: #536583;
  font-weight: 600;
}

.assignment-metric dd {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 700;
  overflow-wrap: anywhere;
}

.assignment-metric--marks {
  border-color: #f8d979;
  background: #fff5d4;
  color: #795000;
}

.assignment-metric--marks dt {
  color: inherit;
}

.assignment-metric--marks dd {
  font-size: 1.55rem;
}

.assignment-card-footer {
  justify-content: flex-end;
  margin-top: auto;
}

.assignment-card-footer button {
  background: #124bf5;
}

@media (max-width: 760px) {
  .assignment-grid {
    grid-template-columns: 1fr;
  }

  .assignment-list-card {
    min-height: auto;
  }
}

@media (prefers-reduced-motion: reduce) {
  .assignment-list-card {
    transition: none;
  }

  .assignment-list-card:hover {
    transform: none;
  }
}
.learning-tasks--list {
  min-height: 0;
  min-width: 0;
  margin: 0;
  padding: 0 0.5rem 0.75rem 0;
  border-top: 0;
  overflow-y: auto;
  overscroll-behavior-y: contain;
}
</style>

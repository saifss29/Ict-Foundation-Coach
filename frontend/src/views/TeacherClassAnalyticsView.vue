<script setup>
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useStore } from "vuex";
import TeacherClassExams from "../components/TeacherClassExams.vue";
import TeacherParentEmailCorrection from "../components/TeacherParentEmailCorrection.vue";

const route = useRoute();
const router = useRouter();
const store = useStore();

const analytics = ref(null);
const isLoading = ref(false);
const loadError = ref("");

const classroomId = computed(() => route.params.classroomId);
const studentsNeedingAttention = computed(() => {
  if (!analytics.value) {
    return [];
  }

  return analytics.value.students.filter((student) => {
    return (
      student.total_attempts === 0 ||
      (student.latest_percentage !== null && student.latest_percentage < 50)
    );
  });
});

async function loadAnalytics() {
  if (isLoading.value) return;

  isLoading.value = true;
  loadError.value = "";

  try {
    const response = await fetch(
      `http://127.0.0.1:5000/api/classes/${classroomId.value}`,
      {
        headers: {
          Authorization: `Bearer ${store.state.auth.accessToken}`,
        },
      },
    );

    if (response.status === 401) {
      store.commit("auth/CLEAR_AUTH");
      await router.replace("/login");
      throw new Error("Your session has expired. Please log in again.");
    }

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Could not load class analytics.");
    }

    analytics.value = data;
  } catch (error) {
    loadError.value =
      error instanceof Error
        ? error.message
        : "Could not load class analytics.";
  } finally {
    isLoading.value = false;
  }
}

function goBackToClasses() {
  router.push("/teacher");
}
function viewAttemptHistory(studentId) {
  router.push({
    name: "teacher-student-attempt-history",
    params: {
      classroomId: classroomId.value,
      studentId,
    },
  });
}

function formatPercentage(percentage) {
  if (percentage === null || percentage === undefined) {
    return "No quiz yet";
  }

  return `${percentage}%`;
}

function formatDate(dateValue) {
  if (!dateValue) {
    return "No activity yet";
  }

  return new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(dateValue));
}

onMounted(loadAnalytics);
</script>

<template>
  <section class="analytics-page">
    <button type="button" class="back-button" @click="goBackToClasses">
      Back to classes
    </button>

    <p v-if="isLoading" class="status-note" role="status">
      Loading class analytics...
    </p>

    <section v-else-if="loadError" class="error-state">
      <h1>Could not load analytics</h1>
      <p>{{ loadError }}</p>

      <div class="error-actions">
        <button type="button" class="secondary-button" @click="loadAnalytics">
          Try again
        </button>

        <button type="button" class="primary-button" @click="goBackToClasses">
          Back to classes
        </button>
      </div>
    </section>

    <div v-else-if="analytics" class="analytics-workspace">
      <header class="analytics-header">
        <div>
          <p class="eyebrow">CLASS ANALYTICS</p>
          <h1>{{ analytics.classroom.name }}</h1>
          <p class="intro">Track student progress and manage class exams.</p>
        </div>

        <div class="join-code">
          <span>JOIN CODE</span>
          <code>{{ analytics.classroom.join_code }}</code>
        </div>
      </header>

      <div class="analytics-exams" tabindex="0" aria-label="Class exams">
        <TeacherClassExams :key="classroomId" :classroom-id="classroomId" />
      </div>

      <div class="analytics-bottom">
        <section
          v-if="analytics.students.length > 0"
          class="attention-panel"
          aria-labelledby="attention-heading"
        >
          <div class="panel-heading">
            <div>
              <p class="eyebrow">TEACHER FOCUS</p>
              <h2 id="attention-heading">Needs attention</h2>
            </div>

            <span class="attention-count">
              {{ studentsNeedingAttention.length }} students
            </span>
          </div>

          <p v-if="studentsNeedingAttention.length === 0" class="all-clear">
            Great! Every student has started learning and no latest quiz score
            is below 50%.
          </p>

          <div v-else class="attention-list">
            <article
              v-for="student in studentsNeedingAttention"
              :key="student.id"
              class="attention-card"
            >
              <div>
                <h3>{{ student.name }}</h3>
                <p>{{ student.email }}</p>
              </div>

              <div class="attention-reason">
                <template v-if="student.total_attempts === 0">
                  <strong>Has not started a quiz yet</strong>
                  <small>Ask the student to begin with any ICT topic.</small>
                </template>

                <template v-else>
                  <strong
                    >{{ student.latest_percentage }}% latest result</strong
                  >
                  <small v-if="student.weakest_topic">
                    Practice: {{ student.weakest_topic.title }}
                  </small>
                </template>
              </div>
            </article>
          </div>
        </section>

        <section class="students-panel" aria-labelledby="students-heading">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">STUDENT PERFORMANCE</p>
              <h2 id="students-heading">Students in this class</h2>
            </div>

            <span class="student-count">
              {{ analytics.students.length }} students
            </span>
          </div>

          <div v-if="analytics.students.length === 0" class="empty-state">
            <h3>No students have joined yet</h3>
            <p>
              Share the join code. Student activity will appear here after
              students join.
            </p>
          </div>

          <div v-else class="student-list">
            <article
              v-for="student in analytics.students"
              :key="student.id"
              class="student-card"
            >
              <div class="student-main">
                <div class="student-avatar" aria-hidden="true">
                  {{ student.name.charAt(0).toUpperCase() }}
                </div>

                <div>
                  <h3>{{ student.name }}</h3>
                  <p>{{ student.email }}</p>
                  <small>Joined {{ formatDate(student.joined_at) }}</small>
                </div>
              </div>

              <div class="student-stat">
                <span>Latest result</span>
                <strong
                  :class="{
                    'good-score': student.latest_percentage >= 70,
                    'needs-support':
                      student.latest_percentage !== null &&
                      student.latest_percentage < 50,
                  }"
                >
                  {{ formatPercentage(student.latest_percentage) }}
                </strong>
              </div>

              <div class="student-stat">
                <span>Quiz attempts</span>
                <strong>{{ student.total_attempts }}</strong>
              </div>

              <div class="student-stat weakness">
                <span>Needs practice</span>

                <template v-if="student.weakest_topic">
                  <strong>{{ student.weakest_topic.title }}</strong>
                  <small
                    >{{ student.weakest_topic.percentage }}% latest score</small
                  >
                </template>

                <strong v-else>Not enough data</strong>
              </div>

              <div class="student-actions">
                <div class="student-stat">
                  <span>Last quiz activity</span>
                  <small>{{ formatDate(student.last_quiz_at) }}</small>
                </div>

                <button
                  type="button"
                  class="history-button"
                  @click="viewAttemptHistory(student.id)"
                >
                  View history
                </button>
              </div>
              <TeacherParentEmailCorrection
                class="parent-correction-row"
                :classroom-id="classroomId"
                :student-id="student.id"
                :student-name="student.name"
              />
            </article>
          </div>
        </section>
      </div>
    </div>
  </section>
</template>

<style scoped>
.analytics-page {
  display: grid;
  gap: 1.5rem;
  min-width: 0;
}

.back-button,
.primary-button,
.secondary-button {
  width: fit-content;
  border: 1px solid transparent;
  border-radius: 0.7rem;
  padding: 0.75rem 0.95rem;
  cursor: pointer;
  font: inherit;
  font-weight: 700;
  transition:
    background-color 0.2s ease,
    color 0.2s ease,
    transform 0.2s ease;
}

.back-button,
.secondary-button {
  border-color: var(--border-color);
  background: var(--surface-color);
  color: var(--accent-color);
}

.back-button:hover,
.secondary-button:hover {
  background: var(--nav-hover);
}

.primary-button {
  background: var(--accent-color);
  color: var(--surface-color);
}

.primary-button:hover {
  background: var(--accent-hover);
}

.back-button:active,
.primary-button:active,
.secondary-button:active {
  transform: scale(0.97);
}

button:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

.analytics-header {
  min-width: 0;
}

.eyebrow {
  margin: 0 0 0.6rem;
  color: var(--accent-color);
  font-size: 0.73rem;
  font-weight: 800;
  letter-spacing: 0.1em;
}

h1,
h2,
h3 {
  margin: 0;
  color: var(--text-primary);
  overflow-wrap: anywhere;
}

h1 {
  font-size: clamp(1.8rem, 4vw, 2.5rem);
  line-height: 1.2;
}

h2 {
  font-size: 1.2rem;
}

h3 {
  font-size: 1rem;
  line-height: 1.4;
}

.intro {
  max-width: 44rem;
  margin: 0.85rem 0 0;
  color: var(--text-secondary);
  line-height: 1.7;
}

.join-code {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  margin-top: 1.25rem;
}

.join-code span,
.student-stat > span {
  color: var(--text-secondary);
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 0.07em;
  text-transform: uppercase;
}

.join-code code {
  border: 1px solid var(--border-color);
  border-radius: 0.55rem;
  padding: 0.5rem 0.7rem;
  background: var(--surface-color);
  color: var(--accent-color);
  font-size: 1rem;
  font-weight: 800;
  letter-spacing: 0.11em;
}

.students-panel,
.error-state {
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 1rem;
  background: var(--surface-color);
}

.attention-panel {
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 1rem;
  padding: 1.5rem;
  background: var(--surface-color);
}

.attention-count {
  flex: 0 0 auto;
  border-radius: 999px;
  padding: 0.4rem 0.65rem;
  background: #fef3c7;
  color: #92400e;
  font-size: 0.82rem;
  font-weight: 800;
}

.attention-list {
  display: grid;
  gap: 0.75rem;
  margin-top: 1.2rem;
}

.attention-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  border: 1px solid var(--border-color);
  border-left: 4px solid #f59e0b;
  border-radius: 0.8rem;
  padding: 1rem;
  background: var(--page-background);
}

.attention-card p,
.attention-reason small {
  display: block;
  margin: 0.25rem 0 0;
  color: var(--text-secondary);
  font-size: 0.85rem;
  line-height: 1.45;
}

.attention-reason {
  display: grid;
  gap: 0.25rem;
  text-align: right;
}

.attention-reason strong {
  color: #b45309;
  font-size: 0.92rem;
}

.all-clear {
  margin: 1.1rem 0 0;
  border-radius: 0.75rem;
  padding: 0.9rem 1rem;
  background: var(--nav-hover);
  color: var(--text-secondary);
  line-height: 1.6;
}

:global(.dark-theme) .attention-count {
  background: #4a3410;
  color: #fde68a;
}

:global(.dark-theme) .attention-reason strong {
  color: #fcd34d;
}

.students-panel {
  padding: 1.5rem;
}

.panel-heading {
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: 1rem;
}

.panel-heading .eyebrow {
  margin-bottom: 0.4rem;
}

.student-count {
  flex: 0 0 auto;
  border-radius: 999px;
  padding: 0.4rem 0.65rem;
  background: var(--nav-hover);
  color: var(--accent-color);
  font-size: 0.82rem;
  font-weight: 700;
}

.student-list {
  display: grid;
  gap: 0.8rem;
  margin-top: 1.35rem;
}

.student-card {
  display: grid;
  grid-template-columns: minmax(12rem, 1.5fr) 0.8fr 0.8fr 1.2fr 1.15fr;
  align-items: center;
  gap: 1rem;
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 0.85rem;
  padding: 1rem;
  background: var(--page-background);
}

.student-main {
  display: flex;
  align-items: center;
  min-width: 0;
  gap: 0.75rem;
}

.student-avatar {
  display: grid;
  flex: 0 0 auto;
  width: 2.5rem;
  height: 2.5rem;
  place-items: center;
  border-radius: 50%;
  background: var(--nav-hover);
  color: var(--accent-color);
  font-weight: 800;
}

.student-main p,
.student-main small,
.student-stat small {
  display: block;
  color: var(--text-secondary);
}

.student-main p {
  overflow: hidden;
  margin: 0.2rem 0;
  font-size: 0.85rem;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.student-main small,
.student-stat small {
  font-size: 0.75rem;
  line-height: 1.45;
}
.student-actions {
  display: grid;
  gap: 0.7rem;
  min-width: 0;
}

.history-button {
  width: fit-content;
  border: 1px solid var(--border-color);
  border-radius: 0.55rem;
  padding: 0.5rem 0.65rem;
  background: var(--surface-color);
  color: var(--accent-color);
  cursor: pointer;
  font: inherit;
  font-size: 0.82rem;
  font-weight: 700;
  transition:
    background-color 0.2s ease,
    transform 0.2s ease;
}

.history-button:hover {
  background: var(--nav-hover);
}

.history-button:active {
  transform: scale(0.97);
}

.history-button:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

.student-stat {
  display: grid;
  gap: 0.35rem;
  min-width: 0;
}

.student-stat strong {
  color: var(--text-primary);
  font-size: 0.95rem;
  overflow-wrap: anywhere;
}

.good-score {
  color: #15803d !important;
}

.needs-support {
  color: #dc2626 !important;
}

.empty-state,
.error-state {
  margin-top: 1.35rem;
  padding: 1.5rem;
  color: var(--text-secondary);
  line-height: 1.7;
}

.empty-state p,
.error-state p {
  margin: 0.55rem 0 0;
}

.error-state {
  margin-top: 0;
}

.error-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-top: 1rem;
}

.status-note {
  margin: 0;
  color: var(--text-secondary);
}

@media (max-width: 1080px) {
  .student-card {
    grid-template-columns: minmax(12rem, 1.4fr) 1fr 1fr;
  }

  .weakness,
  .last-activity {
    grid-column: span 1;
  }
}

@media (max-width: 680px) {
  .attention-panel,
  .students-panel {
    padding: 1rem;
  }

  .panel-heading {
    align-items: flex-start;
    flex-direction: column;
  }

  .attention-card {
    align-items: flex-start;
    flex-direction: column;
  }

  .attention-reason {
    text-align: left;
  }

  .student-card {
    grid-template-columns: 1fr 1fr;
    gap: 1rem 0.75rem;
  }

  .student-main {
    grid-column: 1 / -1;
  }

  .last-activity {
    grid-column: 1 / -1;
  }
  .student-actions {
    grid-column: 1 / -1;
  }
}
.analytics-page :deep(button) {
  border: 1px solid #2450db;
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

.analytics-page :deep(button:hover:not(:disabled)) {
  border-color: #1d3fb8;
  background: #1d3fb8;
  color: #fff;
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.analytics-page :deep(button:active:not(:disabled)) {
  transform: scale(0.98);
}

.analytics-page :deep(button:focus-visible) {
  outline: 2px solid #2450db;
  outline-offset: 3px;
}

.analytics-page :deep(button:disabled) {
  opacity: 0.55;
  cursor: not-allowed;
}
.parent-correction-row {
  grid-column: 1 / -1;
  padding-top: 0.75rem;
  border-top: 1px solid var(--border-color);
}

.analytics-page {
  gap: 0.8rem;
  width: 100%;
  max-width: 100rem;
  margin-inline: auto;
}

.analytics-page > .back-button {
  padding: 0.55rem 0.8rem;
  border-color: var(--border-color);
  background: var(--surface-color);
  color: var(--accent-color);
}

.analytics-page > .back-button:hover:not(:disabled) {
  border-color: var(--accent-color);
  background: var(--nav-hover);
  color: var(--accent-color);
}

.analytics-workspace,
.analytics-bottom {
  display: grid;
  gap: 0.9rem;
  min-width: 0;
}

.analytics-header {
  position: relative;
  isolation: isolate;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 1rem;
  padding: 1rem clamp(1rem, 2.5vw, 2rem);
  border: 1px solid #1268ef;
  border-radius: 1.15rem;
  background:
    radial-gradient(
      ellipse at 85% 115%,
      rgb(109 213 255 / 32%),
      transparent 55%
    ),
    linear-gradient(110deg, #0938c9, #168cf7);
}

.analytics-header .eyebrow {
  margin-bottom: 0.3rem;
  color: #facc15;
}

.analytics-header h1,
.analytics-header .intro {
  color: #fff;
}

.analytics-header h1 {
  font-size: clamp(1.55rem, 3vw, 2.25rem);
}

.analytics-header .intro {
  margin-top: 0.35rem;
  font-size: 0.9rem;
}

.analytics-header .join-code {
  display: grid;
  justify-items: start;
  gap: 0.35rem;
  margin: 0;
  padding: 0.65rem 0.85rem;
  border-radius: 0.8rem;
  background: #daedff;
}

.analytics-header .join-code span {
  color: #33486d;
}

.analytics-header .join-code code {
  background: #f5faff;
  color: #154ac8;
}

.analytics-exams {
  min-width: 0;
  min-height: 0;
}

.analytics-bottom {
  align-items: stretch;
}

.analytics-bottom > .students-panel:only-child {
  grid-column: 1 / -1;
}

.analytics-bottom > section {
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: clamp(0.85rem, 1.35vw, 1.2rem);
}

.analytics-bottom .attention-panel {
  border-color: color-mix(in srgb, var(--border-color) 70%, #f4ab42);
  background: color-mix(in srgb, var(--surface-color) 94%, #ffb74d);
}

.analytics-bottom .attention-list,
.analytics-bottom .student-list {
  gap: 0.6rem;
  margin-top: 0.75rem;
}

.analytics-bottom .attention-card {
  flex-wrap: wrap;
  gap: 0.4rem 0.7rem;
  min-width: 0;
  padding: 0.65rem 0.75rem;
  overflow-wrap: anywhere;
  background: var(--surface-color);
}

.analytics-bottom .attention-reason {
  text-align: start;
}

.analytics-bottom .student-card {
  gap: 0.55rem;
  padding: 0.65rem;
}

.analytics-bottom .student-main > div:last-child {
  min-width: 0;
}

.analytics-bottom .student-actions {
  gap: 0.35rem;
}

.analytics-bottom .parent-correction-row {
  padding-top: 0.45rem;
}

.analytics-bottom .student-card :deep(button) {
  padding: 0.38rem 0.55rem;
  font-size: 0.76rem;
  line-height: 1.3;
  transition:
    background-color 0.18s ease,
    box-shadow 0.18s ease,
    transform 0.18s ease;
}

.analytics-bottom .student-card :deep(button:hover:not(:disabled)) {
  transform: translateX(3px);
}

.analytics-bottom .student-card :deep(button:active:not(:disabled)) {
  transform: scale(0.98);
}

.analytics-header,
.analytics-bottom .attention-card,
.analytics-bottom .student-card {
  transition:
    transform 0.4s ease-in-out,
    box-shadow 0.4s ease-in-out;
}

.analytics-header:hover,
.analytics-bottom .attention-card:hover,
.analytics-bottom .student-card:hover {
  transform: translateY(-6px);
  box-shadow: 0 0.55rem 1.15rem rgb(30 64 175 / 13%);
}

@media (min-width: 1280px) {
  .analytics-bottom {
    grid-template-columns: minmax(0, 1fr) minmax(0, 2.6fr);
  }

  .analytics-bottom .student-card {
    grid-template-columns:
      minmax(0, 1.35fr) minmax(0, 0.65fr) minmax(0, 0.6fr)
      minmax(0, 1.05fr) minmax(0, 1fr);
  }
}

@media (min-width: 1280px) and (min-height: 680px) {
  :global(.has-sidebar:has(.analytics-page) .app-content) {
    position: relative;
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    padding: 1rem clamp(1rem, 1.7vw, 1.5rem);
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.analytics-page) .app-topbar) {
    position: absolute;
    top: 1rem;
    right: clamp(1rem, 1.7vw, 1.5rem);
    margin: 0;
  }

  :global(.has-sidebar:has(.analytics-page) .page-transition-wrapper) {
    display: flex;
    flex: 1;
    min-height: 0;
  }

  .analytics-page:has(.analytics-workspace) {
    grid-template-rows: minmax(3rem, auto) minmax(0, 1fr);
    align-items: center;
  }

  .analytics-workspace {
    align-self: stretch;
    grid-template-rows: auto minmax(0, 1fr) minmax(0, 1.18fr);
    min-height: 0;
  }

  .analytics-bottom {
    min-height: 0;
  }

  .analytics-exams,
  .analytics-bottom .student-list,
  .analytics-bottom .attention-list {
    overflow: auto;
    overscroll-behavior-y: contain;
    scrollbar-gutter: stable;
  }

  .analytics-bottom .student-list,
  .analytics-bottom .attention-list {
    align-content: start;
    min-height: 0;
    padding: 0.4rem 0.3rem 0.3rem;
  }
}

@media (max-width: 540px) {
  .analytics-header {
    grid-template-columns: minmax(0, 1fr);
  }

  .analytics-header .join-code {
    width: fit-content;
  }

  .analytics-bottom .student-main,
  .analytics-bottom .student-stat,
  .analytics-bottom .student-actions {
    min-width: 0;
  }

  .analytics-bottom .student-main p {
    white-space: normal;
    overflow-wrap: anywhere;
  }
}

@media (min-width: 850px) {
  .analytics-header > div:first-child {
    max-width: calc(100% - clamp(7rem, 16vw, 14rem));
  }

  .analytics-header::after {
    position: absolute;
    inset: 0 clamp(9rem, 17vw, 16rem) 0 auto;
    z-index: -1;
    width: clamp(7rem, 16vw, 14rem);
    background: center / contain no-repeat
      url("data:image/webp;base64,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");
    content: "";
    pointer-events: none;
  }
}
</style>

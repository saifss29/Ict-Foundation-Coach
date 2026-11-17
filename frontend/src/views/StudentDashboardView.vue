<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";
import { useStore } from "vuex";

const router = useRouter();
const store = useStore();

const loading = ref(false);
const errors = ref({});
const progress = ref(null);
const weakReport = ref(null);
const quizzes = ref(null);
const tasks = ref(null);
const feedback = ref(null);
const events = ref(null);
const now = ref(Date.now());

let controller = null;
let requestVersion = 0;
let clock = null;

const userName = computed(
  () => store.state.auth.currentUser?.name || "Student",
);

const greeting = computed(() => {
  const hour = new Date(now.value).getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
});

function timestamp(value) {
  return value ? new Date(value).getTime() : NaN;
}

function activeItems(items) {
  return (items || []).filter(
    (item) => timestamp(item.deadline_at) > now.value,
  );
}

const activeQuizzes = computed(() => activeItems(quizzes.value));
const activeTasks = computed(() => activeItems(tasks.value));

const upcomingAssignments = computed(() =>
  [
    ...activeQuizzes.value.map((item) => ({
      key: `quiz-${item.id}`,
      title: item.quiz_title,
      classroom: item.classroom_name,
      deadline: item.deadline_at,
      type: "Quiz",
      to: { name: "student-assignments" },
    })),
    ...activeTasks.value.map((item) => ({
      key: `task-${item.id}`,
      title: item.title,
      classroom: item.classroom_name,
      deadline: item.deadline_at,
      type: item.task_type === "practical" ? "Practical" : "Written",
      to: {
        name: "student-learning-assignment-task",
        params: { assignmentId: String(item.id) },
      },
    })),
  ]
    .sort((a, b) => timestamp(a.deadline) - timestamp(b.deadline))
    .slice(0, 3),
);

const weakTopics = computed(
  () => weakReport.value?.weak_topics?.slice(0, 3) || [],
);

const nextEvents = computed(() =>
  (events.value || [])
    .filter((event) => timestamp(event.ends_at) > now.value)
    .sort((a, b) => timestamp(a.starts_at) - timestamp(b.starts_at))
    .slice(0, 3),
);

const latestFeedback = computed(() => feedback.value?.[0] || null);

const stats = computed(() => [
  {
    label: "Topics practised",
    value: progress.value
      ? `${progress.value.summary.completed_topics} / ${progress.value.summary.total_topics}`
      : "—",
    note: "Topics with a completed practice attempt",
    icon: "▤",
    tone: "blue",
    to: { name: "progress" },
  },
  {
    label: "Teacher feedback",
    note: "Read your teacher's feedback",
    icon: "✉",
    tone: "red",
    to: { name: "student-feedback" },
  },
  {
    label: "Assigned quizzes",
    value: quizzes.value === null ? "—" : activeQuizzes.value.length,
    note: "Quizzes with a deadline still ahead",
    icon: "✓",
    tone: "green",
    to: { name: "student-assignments" },
  },
  {
    label: "Learning tasks",
    value: tasks.value === null ? "—" : activeTasks.value.length,
    note: "Written or practical tasks still open",
    icon: "✎",
    tone: "gold",
    to: { name: "student-learning-assignments" },
  },
]);

const quickLinks = [
  { label: "Quiz Practice", icon: "?", name: "quiz-practice" },
  { label: "My Classes", icon: "▤", name: "student-classes" },
  { label: "Exam Results", icon: "▥", name: "student-exam-results" },
];

function formatDate(value) {
  const time = timestamp(value);
  if (!Number.isFinite(time)) return "Date unavailable";

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(time));
}

function canPractise(topic) {
  return (
    topic.slug === "number-systems" ||
    (store.state.auth.currentUser?.academic_level === "ssc" &&
      topic.slug.startsWith("ssc-ict-"))
  );
}

async function loadDashboard() {
  controller?.abort();
  const version = ++requestVersion;
  const token = store.state.auth.accessToken;

  if (!token) {
    await router.replace({ name: "login" });
    return;
  }

  controller = new AbortController();
  const signal = controller.signal;
  const isCurrent = () =>
    version === requestVersion &&
    !signal.aborted &&
    token === store.state.auth.accessToken;

  loading.value = true;
  errors.value = {};
  progress.value = null;
  weakReport.value = null;
  quizzes.value = null;
  tasks.value = null;
  feedback.value = null;
  events.value = null;
  now.value = Date.now();

  async function get(path) {
    const response = await fetch(`http://127.0.0.1:5000${path}`, {
      headers: { Authorization: `Bearer ${token}` },
      signal,
    });

    if (!isCurrent()) throw new Error("Request cancelled.");

    if (response.status === 401) {
      store.commit("auth/CLEAR_AUTH");
      controller.abort();
      await router.replace({ name: "login" });
      throw new Error("Your session expired.");
    }

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || data.msg || "Could not load this section.");
    }
    return data;
  }

  async function getPages(path, key, filters = {}) {
    const collected = [];

    for (let page = 1; page <= 10000; page += 1) {
      const query = new URLSearchParams({
        ...filters,
        page: String(page),
      });
      const data = await get(`${path}?${query}`);

      if (!Array.isArray(data[key])) {
        throw new Error("The server returned an incomplete list.");
      }

      collected.push(...data[key]);
      if (!data.pagination?.has_more) return collected;
    }

    throw new Error("Too many entries. Open the full page to continue.");
  }

  async function section(key, target, fetchData) {
    try {
      const data = await fetchData();
      if (isCurrent()) target.value = data;
    } catch (error) {
      if (isCurrent()) {
        errors.value[key] =
          error instanceof Error
            ? error.message
            : "Could not load this section.";
      }
    }
  }

  const start = new Date(now.value);
  const end = new Date(start);
  end.setDate(end.getDate() + 30);

  const calendarFilters = {
    starts_at: start.toISOString(),
    ends_at: end.toISOString(),
  };

  try {
    await Promise.allSettled([
      section("progress", progress, () => get("/api/progress")),
      section("weak", weakReport, () => get("/api/progress/weak-topics")),
      section("quizzes", quizzes, () =>
        getPages("/api/quiz-assignments", "assignments", { view: "active" }),
      ),
      section("tasks", tasks, () =>
        getPages("/api/learning-assignments", "assignments"),
      ),
      section("feedback", feedback, async () => {
        const data = await get("/api/feedback/me?page=1");
        return data.feedback;
      }),
      section("events", events, async () => {
        const [personal, assignments, exams] = await Promise.all([
          getPages("/api/calendar-events", "events", calendarFilters),
          getPages(
            "/api/calendar-events/assignments",
            "assignments",
            calendarFilters,
          ),
          getPages("/api/class-exams", "exams", calendarFilters),
        ]);

        return [
          ...personal.map((item) => ({
            ...item,
            key: `personal-${item.id}`,
            label: "Personal event",
          })),
          ...assignments.map((item) => ({
            ...item,
            key: `assignment-${item.id}`,
            label: "Assignment",
          })),
          ...exams.map((item) => ({
            ...item,
            key: `exam-${item.id}`,
            label: "Class exam",
          })),
        ];
      }),
    ]);
  } finally {
    if (version === requestVersion) loading.value = false;
  }
}

onMounted(() => {
  loadDashboard();
  clock = window.setInterval(() => {
    now.value = Date.now();
  }, 60000);
});

onBeforeUnmount(() => {
  requestVersion += 1;
  controller?.abort();
  window.clearInterval(clock);
});

// Dashboard calendar: local display only; full schedule opens the Calendar page.
const calendarOffset = ref(0);
const calendarWeekdays = ["M", "T", "W", "T", "F", "S", "S"];
const calendarMonth = computed(() => {
  const today = new Date(now.value);
  return new Date(
    today.getFullYear(),
    today.getMonth() + calendarOffset.value,
    1,
  );
});
const calendarMonthLabel = computed(() =>
  new Intl.DateTimeFormat("en", { month: "long", year: "numeric" }).format(
    calendarMonth.value,
  ),
);
const calendarDays = computed(() => {
  const month = calendarMonth.value;
  const today = new Date(now.value);
  const firstWeekday = (month.getDay() + 6) % 7;
  const count = new Date(
    month.getFullYear(),
    month.getMonth() + 1,
    0,
  ).getDate();
  const cells = Math.ceil((firstWeekday + count) / 7) * 7;
  return Array.from({ length: cells }, (_, index) => {
    const date = new Date(
      month.getFullYear(),
      month.getMonth(),
      index - firstWeekday + 1,
    );
    return {
      key: `${date.getFullYear()}-${date.getMonth() + 1}-${date.getDate()}`,
      number: date.getDate(),
      inMonth: date.getMonth() === month.getMonth(),
      today: date.toDateString() === today.toDateString(),
      label: new Intl.DateTimeFormat("en", { dateStyle: "full" }).format(date),
    };
  });
});
</script>

<template>
  <section class="student-dashboard" :aria-busy="loading">
    <div class="dashboard-layout">
      <div class="dashboard-main">
        <section class="welcome-banner">
          <div>
            <header class="dashboard-heading">
              <div>
                <p class="eyebrow">STUDENT DASHBOARD</p>
                <h1>Your learning, in one place</h1>
              </div>
            </header>
            <h2>{{ greeting }}, {{ userName }}</h2>
            <p>
              Choto choto practice-ei boro progress hoy. Ajke ekta topic bujhe
              nao, ar nijer learning-e arekta dhap egiye jao.
            </p>
            <RouterLink class="button maira-button" :to="{ name: 'home' }">
              ✦ Ask Maira
            </RouterLink>
          </div>
          <div class="dashboard-art" aria-hidden="true">
            <span class="art-code">&lt;/&gt;</span>
            <span class="art-dot"></span>
            <span class="art-spark">✦</span>
          </div>
        </section>

        <p v-if="loading" class="status" role="status">
          Loading your learning overview...
        </p>

        <div class="stats-grid">
          <RouterLink
            v-for="stat in stats"
            :key="stat.label"
            :to="stat.to"
            class="stat-card"
          >
            <span class="stat-art" :class="stat.tone" aria-hidden="true">
              {{ stat.icon }}
            </span>
            <div class="stat-copy">
              <p>{{ stat.label }}</p>
              <strong>{{ stat.value }}</strong>
              <small>{{ stat.note }}</small>
            </div>
          </RouterLink>
        </div>

        <p v-if="errors.progress" class="error" role="alert">
          Progress: {{ errors.progress }}
        </p>

        <section class="panel quick-links">
          <h2>Quick links</h2>
          <RouterLink
            v-for="link in quickLinks"
            :key="link.name"
            :to="{ name: link.name }"
            class="quick-link"
          >
            <span class="stat-icon blue" aria-hidden="true">{{
              link.icon
            }}</span>
            {{ link.label }}
            <span class="quick-arrow" aria-hidden="true"></span>
          </RouterLink>
        </section>
      </div>

      <aside class="dashboard-rail" aria-label="Schedule and upcoming events">
        <section
          class="schedule-section"
          aria-labelledby="dashboard-schedule-heading"
        >
          <div class="panel-heading schedule-heading">
            <h2 id="dashboard-schedule-heading">My schedule</h2>
            <RouterLink class="text-link" :to="{ name: 'calendar' }"
              >Open calendar
            </RouterLink>
          </div>
          <div class="mini-calendar">
            <div class="calendar-month-heading">
              <button
                type="button"
                class="calendar-nav"
                aria-label="Previous month"
                @click="calendarOffset -= 1"
              >
                ‹
              </button>
              <span aria-live="polite">{{ calendarMonthLabel }}</span>
              <button
                type="button"
                class="calendar-nav"
                aria-label="Next month"
                @click="calendarOffset += 1"
              >
                ›
              </button>
            </div>
            <div class="calendar-dates">
              <span
                v-for="(weekday, index) in calendarWeekdays"
                :key="`weekday-${index}`"
                class="calendar-weekday"
                aria-hidden="true"
                >{{ weekday }}</span
              >
              <RouterLink
                v-for="day in calendarDays"
                :key="day.key"
                :to="{ name: 'calendar' }"
                class="calendar-date"
                :class="{
                  'outside-month': !day.inMonth,
                  'is-today': day.today,
                }"
                :aria-label="`${day.label}. Open calendar`"
                :aria-current="day.today ? 'date' : undefined"
                >{{ day.number }}</RouterLink
              >
            </div>
          </div>
        </section>

        <section class="panel">
          <div class="panel-heading">
            <h2>Upcoming events</h2>
            <RouterLink class="text-link" :to="{ name: 'calendar' }">
              Open calendar
            </RouterLink>
          </div>

          <p class="section-note">Next 30 days</p>
          <p v-if="errors.events" class="error">{{ errors.events }}</p>

          <div class="item-list">
            <article
              v-for="event in nextEvents"
              :key="event.key"
              class="list-item"
            >
              <span class="stat-icon blue" aria-hidden="true">▦</span>
              <div class="item-content">
                <h3>{{ event.title }}</h3>
                <p>{{ event.label }}</p>
                <small>{{ formatDate(event.starts_at) }}</small>
              </div>
            </article>
          </div>

          <p
            v-if="!loading && !errors.events && !nextEvents.length"
            class="empty"
          >
            Next 30 days-e kono event nei.
          </p>
        </section>
      </aside>
    </div>
  </section>
</template>

<style scoped>
.student-dashboard {
  display: grid;
  gap: 1.25rem;
  max-width: 90rem;
  min-width: 0;
  margin-inline: auto;
  color: var(--text-primary);
  font-family: system-ui, sans-serif;
}

.dashboard-heading,
.panel-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

h1,
h2,
h3,
p {
  margin: 0;
}

h1,
h2,
h3 {
  overflow-wrap: anywhere;
}

h1 {
  margin-top: 0.45rem;
  font-size: clamp(1.65rem, 3vw, 2.5rem);
}

h2 {
  font-size: 1.15rem;
}

h3 {
  font-size: 0.95rem;
  line-height: 1.5;
}

.eyebrow {
  color: var(--accent-color);
  font-size: 0.73rem;
  font-weight: 800;
  letter-spacing: 0.1em;
}

.dashboard-layout {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(17rem, 1fr);
  gap: 1.25rem;
  align-items: start;
}

.dashboard-main,
.dashboard-rail {
  display: grid;
  align-content: start;
  gap: 1rem;
  min-width: 0;
}

/* Welcome banner */

.welcome-banner {
  position: relative;
  min-width: 0;
  padding: 1.5rem 8rem 1.5rem 1.5rem;
  border: 1px solid #f3dd91;
  border-radius: 1.2rem;
  background:
    radial-gradient(
      circle at 95% 15%,
      rgb(255 255 255 / 55%),
      transparent 12rem
    ),
    linear-gradient(120deg, #f4d774, #f8e8ad 55%, #f4f7ff);
}

.welcome-banner h2 {
  color: #172554;
  font-size: clamp(1.45rem, 2.8vw, 2.15rem);
}

.welcome-banner p {
  max-width: 42rem;
  margin: 0.65rem 0 1rem;
  color: #475569;
  font-size: 0.95rem;
  line-height: 1.6;
}

.dashboard-art {
  position: absolute;
  top: 50%;
  inset-inline-end: 1rem;
  display: grid;
  place-items: center;
  width: 6rem;
  height: 6rem;
  transform: translateY(-50%);
}

.art-code {
  display: grid;
  place-items: center;
  width: 4.5rem;
  height: 4.5rem;
  border-radius: 1.2rem;
  background: linear-gradient(145deg, #4176fa, #2450db);
  color: #facc15;
  font-size: 1.65rem;
  font-weight: 900;
  box-shadow:
    0 0.3rem #1838a3,
    0 0.75rem 1.2rem rgb(30 64 175 / 24%);
  transform: rotate(9deg);
}

.art-dot {
  position: absolute;
  top: 0;
  right: 0;
  width: 0.85rem;
  height: 0.85rem;
  border-radius: 50%;
  background: #fb923c;
}

.art-spark {
  position: absolute;
  bottom: 0;
  left: 0;
  color: #2450db;
  font-size: 1.2rem;
}

/* Statistics and learning panels */

.stats-grid,
.learning-grid {
  display: grid;
  gap: 0.85rem;
}

.stats-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.learning-grid {
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
  align-items: start;
}

.stat-card,
.panel {
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 1rem;
  background: var(--surface-color);
  box-shadow: 0 0.5rem 1.2rem rgb(15 23 42 / 4%);
}

.panel {
  padding: 1rem;
}

.panel-heading {
  align-items: flex-start;
}

.stat-card {
  display: block;
  overflow: hidden;
  color: var(--text-primary);
  text-decoration: none;
}

.stat-art,
.stat-icon {
  display: grid;
  place-items: center;
  font-weight: 800;
}

.stat-art {
  height: 4.75rem;
  font-size: 2.6rem;
  text-shadow: 0 3px 7px rgb(15 23 42 / 18%);
}

.stat-icon {
  width: 2.4rem;
  height: 2.4rem;
  flex: 0 0 auto;
  border-radius: 0.7rem;
  font-size: 1.15rem;
}

.blue {
  background: rgb(37 80 219 / 12%);
  color: var(--accent-color);
}

.red {
  background: rgb(220 38 38 / 12%);
  color: #dc2626;
}

.green {
  background: rgb(22 163 74 / 12%);
  color: #16a34a;
}

.gold {
  background: rgb(217 119 6 / 12%);
  color: #d97706;
}

.stat-copy {
  padding: 0.75rem;
}

.stat-copy p {
  font-size: 0.85rem;
  font-weight: 700;
}

.stat-copy strong {
  display: block;
  margin: 0.3rem 0;
  font-size: 1.6rem;
}

.stat-copy small {
  display: block;
  font-size: 0.72rem;
}

small,
.section-note,
.status,
.empty,
.item-content p {
  color: var(--text-secondary);
  line-height: 1.6;
}

/* Assignment, topic and event lists */

.item-list {
  display: grid;
  gap: 0.55rem;
  margin-top: 0.75rem;
}

.item-list:empty {
  display: none;
}

.list-item {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  min-width: 0;
  padding: 0.75rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
}

.item-content {
  flex: 1;
  min-width: 0;
  overflow-wrap: anywhere;
}

.item-content p {
  margin-top: 0.25rem;
  font-size: 0.82rem;
}

.item-content small {
  display: block;
  margin-top: 0.25rem;
}

.badge {
  display: inline-block;
  margin-bottom: 0.4rem;
  padding: 0.2rem 0.5rem;
  border-radius: 99px;
  background: var(--nav-hover);
  color: var(--accent-color);
  font-size: 0.72rem;
  font-weight: 700;
}

/* Buttons */

.button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  flex-shrink: 0;
  padding: 0.7rem 0.9rem;
  border: 1px solid #2450db;
  border-radius: 0.65rem;
  background: #2450db;
  color: #fff;
  font: inherit;
  font-size: 0.85rem;
  font-weight: 700;
  text-decoration: none;
  cursor: pointer;
}

.small-button {
  padding: 0.45rem 0.6rem;
  font-size: 0.78rem;
}

.button,
.stat-card,
.quick-link,
.text-link {
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.button:hover:not(:disabled) {
  background: #1d3fb8;
  border-color: #1d3fb8;
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.button:active:not(:disabled) {
  transform: scale(0.98);
}

.button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.button.maira-button {
  border-color: #800000;
  background: #800000;
  color: #fff;
}

.button.maira-button:hover:not(:disabled) {
  border-color: #650000;
  background: #650000;
  box-shadow: 0 0.6rem 1rem rgb(128 0 0 / 20%);
}

.button.maira-button:focus-visible {
  outline-color: #800000;
}

/* Text links */

.text-link {
  display: inline-block;
  color: var(--accent-color);
  font-size: 0.82rem;
  font-weight: 700;
  text-decoration: none;
}

.text-link:hover {
  text-decoration: underline;
  text-underline-offset: 4px;
  transform: translateX(2px);
}

.task-link {
  margin-top: 0.65rem;
}

/* Teacher feedback */

.feedback-preview {
  margin-top: 0.85rem;
  padding: 1rem;
  border-radius: 0.85rem;
  background: var(--nav-hover);
}

.feedback-preview h3 {
  margin-top: 0.65rem;
}

.feedback-message {
  margin: 0.7rem 0;
  line-height: 1.7;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.section-note,
.empty {
  margin-top: 0.8rem;
  font-size: 0.85rem;
}

.error {
  margin-top: 0.8rem;
  color: #dc2626;
  line-height: 1.6;
}

/* Quick links */

.quick-links {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  align-items: center;
  gap: 0.65rem;
}

.quick-links h2 {
  grid-column: 1 / -1;
}

.quick-link {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  min-width: 0;
  padding: 0.55rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
  color: var(--accent-color);
  font-size: 0.85rem;
  font-weight: 700;
  text-decoration: none;
  overflow-wrap: anywhere;
}

.quick-arrow,
.quick-link > span:last-child {
  margin-left: auto;
}

.stat-card:hover,
.quick-link:hover {
  background: var(--nav-hover);
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 12%);
  transform: translateY(-2px);
}

/* Keyboard focus */

a:focus-visible,
button:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 4px;
}

/* Dark theme */

:global(.dark-theme) .welcome-banner {
  border-color: #715d1f;
  background: linear-gradient(120deg, #5d4d18, #352f22, #132442);
}

:global(.dark-theme) .welcome-banner h2 {
  color: #fff;
}

:global(.dark-theme) .welcome-banner p {
  color: #e2e8f0;
}

/* Responsive layout */

@media (max-width: 1200px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .learning-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 960px) {
  .dashboard-layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .dashboard-heading {
    align-items: flex-start;
    flex-direction: column;
  }

  .welcome-banner {
    padding: 1.15rem;
  }

  .dashboard-art {
    display: none;
  }

  .quick-links {
    grid-template-columns: 1fr;
  }

  .list-item {
    flex-wrap: wrap;
  }
}

@media (max-width: 480px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
}

/* Respect reduced-motion preferences */

@media (prefers-reduced-motion: reduce) {
  .button,
  .stat-card,
  .quick-link,
  .text-link {
    transition: none;
  }

  .button:hover:not(:disabled),
  .button:active:not(:disabled),
  .stat-card:hover,
  .quick-link:hover,
  .text-link:hover {
    transform: none;
  }
}
/* Cursor nile smoothly upore uthbe, sorale fire ashbe */
.stat-card,
.panel,
.welcome-banner,
.quick-link {
  transition:
    transform 0.25s ease,
    box-shadow 0.25s ease,
    background-color 0.25s ease;
}

@media (hover: hover) and (prefers-reduced-motion: no-preference) {
  .stat-card:hover,
  .panel:hover,
  .welcome-banner:hover,
  .quick-link:hover {
    transform: translateY(-6px);
  }
}
.stat-card,
.panel,
.welcome-banner,
.quick-link {
  transform: translateY(0);
  transition: transform 0.4s ease-in-out !important;
}

.stat-card:hover,
.panel:hover,
.welcome-banner:hover,
.quick-link:hover {
  transform: translateY(-6px);
}

/* Dashboard arrangement based on the supplied sidebar-free reference. */
.student-dashboard {
  width: 100%;
  max-width: 100rem;
  gap: 1rem;
}
.dashboard-layout {
  grid-template-columns: minmax(0, 2.15fr) minmax(17rem, 1fr);
  gap: 2rem;
}
.dashboard-main {
  gap: 1.25rem;
}
.welcome-banner {
  display: flex;
  align-items: center;
  padding: 1.5rem 8rem 1.5rem 1.5rem;
  border-color: #1268ef;
  background: linear-gradient(110deg, #0646f5, #168cf7);
}
.welcome-banner h2 {
  color: #fff;
  font-size: clamp(1.4rem, 2vw, 2rem);
}
.welcome-banner p {
  color: #eaf3ff;
  font-size: 0.88rem;
}
.stats-grid {
  gap: 1rem;
  align-items: stretch;
}
.stat-card {
  display: flex;
  flex-direction: column;
}
.stat-art {
  height: clamp(4rem, 13dvh, 8rem);
  font-size: clamp(2.3rem, 5dvh, 3.8rem);
  flex-shrink: 0;
}
.stat-copy {
  flex: 1;
  padding: 0.85rem;
}
.stat-copy strong {
  font-size: 1.6rem;
}
.stat-copy small {
  font-size: 0.72rem;
  line-height: 1.5;
}
.quick-links {
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
  gap: 0.85rem;
}
.quick-links > h2 {
  font-size: 1.2rem;
  margin-bottom: 0.15rem;
}
.quick-link {
  min-height: clamp(5.5rem, 13dvh, 8rem);
  padding: 1rem;
  align-items: center;
  border: 1px solid #f1cf83;
  background: #fff4db;
  font-size: 0.95rem;
  border-radius: 1rem;
}
.quick-link:nth-of-type(2) {
  background: #eadeff;
  border-color: #d7c1fb;
}
.quick-link:nth-of-type(3) {
  background: #dfefff;
  border-color: #bddbff;
}
.dashboard-rail {
  align-content: start;
  gap: 1.5rem;
}
.schedule-section {
  min-width: 0;
}
.schedule-heading {
  margin-bottom: 0.85rem;
  align-items: center;
}
.schedule-heading h2 {
  font-size: 1.25rem;
}
.mini-calendar {
  border-radius: 1rem;
  background: var(--surface-color);
  padding: 1rem;
  border: 1px solid var(--border-color);
}
.calendar-month-heading {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.6rem;
  color: var(--text-secondary);
  font-size: 0.82rem;
}
.calendar-nav {
  border: 0;
  background: transparent;
  color: var(--text-secondary);
  width: 2rem;
  height: 2rem;
  cursor: pointer;
  font: inherit;
  font-size: 1.3rem;
}
.calendar-dates {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 0.25rem;
}
.calendar-weekday,
.calendar-date {
  display: grid;
  place-items: center;
  min-width: 0;
  height: clamp(1.8rem, 3.7dvh, 2.6rem);
  font-size: 0.75rem;
}
.calendar-weekday {
  color: var(--accent-color);
  font-weight: 700;
}
.calendar-date {
  color: var(--text-primary);
  text-decoration: none;
  border-radius: 0.6rem;
}
.calendar-date.outside-month {
  color: var(--text-secondary);
  opacity: 0.45;
}
.calendar-date.is-today {
  color: #fff;
  background: #0867f9;
  font-weight: 800;
}
.calendar-date:hover {
  outline: 1px solid var(--accent-color);
  outline-offset: -1px;
}
.dashboard-rail > .panel {
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}
.dashboard-rail > .panel h2 {
  font-size: 1.2rem;
}
.dashboard-rail .list-item {
  padding: 0.85rem;
  border-radius: 0.85rem;
  background: var(--surface-color);
  flex-wrap: wrap;
}
.dashboard-rail .empty {
  padding: 1rem;
  border-radius: 0.85rem;
  background: var(--surface-color);
  border: 1px solid var(--border-color);
}
:global(.dark-theme) .quick-link {
  background: #352f22;
  border-color: #715d1f;
}
:global(.dark-theme) .quick-link:nth-of-type(2) {
  background: #302543;
  border-color: #634c83;
}
:global(.dark-theme) .quick-link:nth-of-type(3) {
  background: #193350;
  border-color: #345a80;
}
@media (min-width: 1100px) {
  :global(.has-sidebar:has(.student-dashboard) .app-content) {
    position: relative;
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }
  :global(.has-sidebar:has(.student-dashboard) .app-topbar) {
    position: absolute;
    top: 1rem;
    right: 1rem;
    margin: 0;
  }
  :global(.has-sidebar:has(.student-dashboard) .page-transition-wrapper) {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }
  .student-dashboard {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }
  .dashboard-heading {
    flex-shrink: 0;
    min-height: 3.25rem;
    padding-inline-end: 14rem;
    box-sizing: border-box;
  }
  .dashboard-heading h1 {
    font-size: clamp(1.5rem, 1.8vw, 2rem);
  }
  .dashboard-layout {
    flex: 1;
    min-height: 0;
    grid-template-rows: minmax(0, 1fr);
    align-items: stretch;
    padding: 0.4rem;
  }
  .dashboard-main {
    display: flex;
    flex-direction: column;
    min-height: 0;
    overflow-y: auto;
    padding: 0.4rem;
  }
  .dashboard-main > * {
    flex-shrink: 0;
  }
  .welcome-banner {
    min-height: clamp(9rem, 20dvh, 12rem);
  }
  .stats-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
  .quick-links {
    margin-top: auto;
  }
  .dashboard-rail {
    display: flex;
    flex-direction: column;
    min-height: 0;
    overflow-y: auto;
    padding: 0.4rem;
  }
  .dashboard-rail > * {
    flex-shrink: 0;
  }
}
@media (min-width: 1100px) and (max-height: 800px) {
  .dashboard-main,
  .dashboard-rail {
    gap: 0.85rem;
  }
  .welcome-banner {
    min-height: 8rem;
    padding: 0.85rem 6rem 0.85rem 1rem;
  }
  .welcome-banner h2 {
    font-size: 1.4rem;
  }
  .welcome-banner p {
    margin: 0.4rem 0 0.6rem;
  }
  .stat-art {
    height: 3.5rem;
    font-size: 2.4rem;
  }
  .stat-copy {
    padding: 0.6rem;
  }
  .quick-link {
    min-height: 4.5rem;
    padding: 0.65rem;
  }
  .mini-calendar {
    padding: 0.75rem;
  }
  .calendar-weekday,
  .calendar-date {
    height: 1.65rem;
  }
}
@media (max-width: 1099px) {
  .dashboard-layout {
    grid-template-columns: 1fr;
  }
  .dashboard-rail {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: start;
  }
}
@media (max-width: 560px) {
  .dashboard-rail {
    grid-template-columns: 1fr;
  }
  .welcome-banner {
    padding: 1rem;
  }
  .quick-link {
    min-height: 4rem;
  }
}
.welcome-banner .dashboard-heading {
  min-height: 0;
  padding: 0;
  margin-bottom: 1rem;
}

.welcome-banner .dashboard-heading .eyebrow {
  margin: 0 0 0.35rem;
  color: #facc15;
}

.welcome-banner .dashboard-heading h1 {
  margin: 0;
  color: #facc15;
  font-size: clamp(1.5rem, 2vw, 2rem);
  line-height: 1.25;
}
@media (min-width: 1100px) {
  .dashboard-rail {
    padding-top: 4.5rem;
    box-sizing: border-box;
  }
}
</style>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";
import { useStore } from "vuex";

const router = useRouter();
const store = useStore();

const classes = ref([]);
const visibleClasses = computed(() =>
  classes.value.filter(
    (classroom) =>
      String(classroom.academic_level ?? "").toLowerCase() !== "hsc" &&
      !/(?:^|[^a-z0-9])hsc(?:$|[^a-z0-9])/i.test(classroom.name ?? ""),
  ),
);
const className = ref("");
const isLoading = ref(false);
const isCreating = ref(false);
const loadError = ref("");
const createError = ref("");
const successMessage = ref("");
const copiedCode = ref("");

const teacherName = computed(() => {
  return store.state.auth.currentUser?.name || "Teacher";
});

async function requestClasses(options = {}) {
  const response = await fetch("http://127.0.0.1:5000/api/classes", {
    ...options,
    headers: {
      ...options.headers,
      Authorization: `Bearer ${store.state.auth.accessToken}`,
    },
  });

  if (response.status === 401) {
    store.commit("auth/CLEAR_AUTH");
    await router.replace("/login");
    throw new Error("Your session has expired. Please log in again.");
  }

  const data = await response.json();

  if (!response.ok) {
    const validationMessage = Object.values(data.messages || {})
      .flat()
      .find((message) => typeof message === "string");

    throw new Error(
      validationMessage || data.error || "Could not complete the request.",
    );
  }

  return data;
}

async function loadClasses() {
  if (isLoading.value) return;

  isLoading.value = true;
  loadError.value = "";

  try {
    const data = await requestClasses();
    classes.value = data.classes;
  } catch (error) {
    loadError.value =
      error instanceof Error ? error.message : "Could not load classes.";
  } finally {
    isLoading.value = false;
  }
}

async function createClass() {
  if (isCreating.value || isLoading.value) return;

  createError.value = "";
  successMessage.value = "";

  const name = className.value.trim();

  if (name.length < 2 || name.length > 100) {
    createError.value = "Class name must be between 2 and 100 characters.";
    return;
  }

  isCreating.value = true;

  try {
    const data = await requestClasses({
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ name }),
    });

    className.value = "";
    successMessage.value = `${data.classroom.name} created successfully.`;

    // Keep a previously failed list visible as an error until it is reloaded.
    if (loadError.value) {
      await loadClasses();
    } else {
      classes.value = [data.classroom, ...classes.value];
    }
  } catch (error) {
    createError.value =
      error instanceof Error ? error.message : "Could not create class.";
  } finally {
    isCreating.value = false;
  }
}
async function copyJoinCode(joinCode) {
  try {
    await navigator.clipboard.writeText(joinCode);
  } catch {
    const temporaryInput = document.createElement("textarea");

    temporaryInput.value = joinCode;
    temporaryInput.setAttribute("readonly", "");
    temporaryInput.style.position = "fixed";
    temporaryInput.style.opacity = "0";

    document.body.appendChild(temporaryInput);
    temporaryInput.select();

    document.execCommand("copy");
    temporaryInput.remove();
  }

  copiedCode.value = joinCode;

  window.setTimeout(() => {
    if (copiedCode.value === joinCode) {
      copiedCode.value = "";
    }
  }, 1800);
}
function viewClassAnalytics(classroomId) {
  router.push(`/teacher/classes/${classroomId}`);
}

onMounted(loadClasses);

const calendarOffset = ref(0);
const now = ref(new Date());
const scheduleEvents = ref([]);
const scheduleLoading = ref(true);
const scheduleError = ref("");
const calendarWeekdays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const monthFormatter = new Intl.DateTimeFormat("en", {
  month: "long",
  year: "numeric",
});
const dateFormatter = new Intl.DateTimeFormat("en", {
  dateStyle: "medium",
  timeStyle: "short",
});
const fullDateFormatter = new Intl.DateTimeFormat("en", { dateStyle: "full" });

const calendarRoute = computed(() => {
  const routes = router.getRoutes();
  const route =
    routes.find(({ name }) => name === "teacher-calendar") ||
    routes.find(
      ({ name, meta }) =>
        name === "calendar" && (!meta.role || meta.role === "teacher"),
    );

  return route ? { name: route.name } : null;
});

const calendarMonth = computed(
  () =>
    new Date(
      now.value.getFullYear(),
      now.value.getMonth() + calendarOffset.value,
      1,
    ),
);

const calendarDays = computed(() => {
  const month = calendarMonth.value;
  const year = month.getFullYear();
  const monthNumber = month.getMonth();
  const firstWeekday = (month.getDay() + 6) % 7;
  const count = new Date(year, monthNumber + 1, 0).getDate();
  const cells = Math.ceil((firstWeekday + count) / 7) * 7;

  return Array.from({ length: cells }, (_, index) => {
    const date = new Date(year, monthNumber, index - firstWeekday + 1);
    return {
      key: date.toDateString(),
      number: date.getDate(),
      inMonth: date.getMonth() === monthNumber,
      today: date.toDateString() === now.value.toDateString(),
      label: fullDateFormatter.format(date),
    };
  });
});

const scheduleEnd = computed(() => {
  const end = new Date(now.value);
  end.setDate(end.getDate() + 30);
  return end;
});

function eventTime(value) {
  return value ? new Date(value).getTime() : NaN;
}

const upcomingEvents = computed(() =>
  scheduleEvents.value
    .filter(({ starts_at, ends_at }) => {
      const start = eventTime(starts_at);
      const end = eventTime(ends_at);
      return (
        start < scheduleEnd.value.getTime() &&
        (Number.isFinite(end) ? end : start) >= now.value.getTime()
      );
    })
    .sort(
      (first, second) =>
        eventTime(first.starts_at) - eventTime(second.starts_at),
    )
    .slice(0, 3),
);

const scheduleController = new AbortController();
let scheduleClock;

async function loadSchedule() {
  const token = store.state.auth.accessToken;
  const signal = scheduleController.signal;
  const isCurrent = () =>
    !signal.aborted && token === store.state.auth.accessToken;
  const filters = {
    starts_at: now.value.toISOString(),
    ends_at: scheduleEnd.value.toISOString(),
  };
  const feeds = [
    {
      path: "/api/calendar-events",
      key: "events",
      tone: "lavender",
      label: "Personal event",
    },
    {
      path: "/api/calendar-events/assignments",
      key: "assignments",
      tone: "sky",
      label: "Assignment",
    },
    {
      path: "/api/class-exams",
      key: "exams",
      tone: "mint",
      label: "Class exam",
    },
  ];

  if (!token) {
    scheduleLoading.value = false;
    return;
  }

  async function fetchFeed(feed) {
    const items = [];

    for (let page = 1; page <= 10000; page += 1) {
      const query = new URLSearchParams({ ...filters, page: String(page) });
      const response = await fetch(
        `http://127.0.0.1:5000${feed.path}?${query}`,
        {
          headers: { Authorization: `Bearer ${token}` },
          signal,
        },
      );

      if (!response.ok) throw new Error("Could not load calendar events.");

      const data = await response.json();
      if (!Array.isArray(data[feed.key]))
        throw new Error("Invalid calendar response.");

      items.push(...data[feed.key]);
      if (!data.pagination?.has_more) {
        return items.map((item) => ({
          ...item,
          key: `${feed.key}-${item.id}`,
          tone: feed.tone,
          label: feed.label,
        }));
      }
    }

    throw new Error("Too many calendar entries.");
  }

  const results = await Promise.allSettled(feeds.map(fetchFeed));
  if (!isCurrent()) return;

  const available = results.filter((result) => result.status === "fulfilled");
  scheduleEvents.value = available.flatMap((result) => result.value);
  scheduleError.value = !available.length
    ? "Upcoming events are unavailable."
    : available.length < feeds.length
      ? "Some calendar events are unavailable."
      : "";
  scheduleLoading.value = false;
}

onMounted(() => {
  loadSchedule();
  scheduleClock = window.setInterval(() => {
    now.value = new Date();
  }, 60000);
});

onBeforeUnmount(() => {
  scheduleController.abort();
  window.clearInterval(scheduleClock);
});
</script>

<template>
  <section class="teacher-dashboard">
    <div class="teacher-main">
      <header class="dashboard-header teacher-hero">
        <div class="teacher-hero-copy">
          <p class="eyebrow">TEACHER DASHBOARD</p>
          <p class="teacher-hero-title">Your classrooms, in one place</p>
          <h1>Welcome, {{ teacherName }}</h1>
          <p class="intro">
            Create classes and share join codes with your students.
          </p>
        </div>

        <svg
          class="teacher-hero-art"
          viewBox="0 0 384 214"
          width="384"
          height="214"
          fill="none"
          aria-hidden="true"
        >
          <defs>
            <linearGradient
              id="teacher-board-blue"
              x1="164"
              y1="31"
              x2="343"
              y2="156"
              gradientUnits="userSpaceOnUse"
            >
              <stop stop-color="#2a5bc4" />
              <stop offset="1" stop-color="#122a73" />
            </linearGradient>
            <linearGradient
              id="teacher-board-gold"
              x1="154"
              y1="32"
              x2="355"
              y2="160"
              gradientUnits="userSpaceOnUse"
            >
              <stop stop-color="#fff193" />
              <stop offset=".55" stop-color="#ffca3a" />
              <stop offset="1" stop-color="#eca00a" />
            </linearGradient>
            <linearGradient
              id="teacher-book-blue"
              x1="71"
              y1="136"
              x2="91"
              y2="171"
              gradientUnits="userSpaceOnUse"
            >
              <stop stop-color="#73a8ff" />
              <stop offset=".65" stop-color="#2861ee" />
              <stop offset="1" stop-color="#1639a7" />
            </linearGradient>
          </defs>
          <path
            d="M280 13c48-3 89 34 89 83 0 34-21 67-53 80m-18-181c50 5 90 43 97 89"
            stroke="#fff"
            stroke-opacity=".16"
            stroke-width="2"
          />
          <ellipse
            cx="191"
            cy="187"
            rx="173"
            ry="17"
            fill="#0644c2"
            opacity=".42"
          />
          <path
            d="m183 140-24 45h15l25-44m107-1 15 45h-16l-17-45"
            fill="#e5a215"
          />
          <path
            d="m190 140-24 45h8l25-44m107-1 15 45h-8l-17-45"
            fill="#ffcf4d"
          />
          <path
            d="m147 44 191-10c10 0 14 6 12 16l-13 95c-1 8-6 12-14 12H142c-8 0-13-6-12-14l6-87c1-7 4-12 11-12Z"
            fill="#a96608"
          />
          <path
            d="m145 38 189-11c10 0 14 5 13 14l-14 99c-1 8-6 13-14 13H139c-8 0-13-5-12-13l8-88c1-8 4-13 10-14Z"
            fill="url(#teacher-board-gold)"
          />
          <path
            d="m149 49 181-10c5 0 7 2 6 7l-13 90c0 3-2 5-6 5H143c-4 0-5-2-5-6l8-81c0-3 1-5 3-5Z"
            fill="url(#teacher-board-blue)"
            stroke="#9f650d"
            stroke-width="2"
          />
          <path
            d="m163 71 72-3m-75 20 59-2m-61 19 44-1m66-34-12 13 10 12m24-26 10 12-14 13m-5-30-9 36"
            stroke="#f5f9ff"
            stroke-width="4"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
          <rect x="272" y="131" width="31" height="10" rx="3" fill="#f5f9ff" />
          <path
            d="m36 161 56-9 40 6-4 25-75 7c-14 1-24-9-22-18 1-5 2-8 5-11Z"
            fill="#f0a11a"
          />
          <path d="m36 159 56-9 40 7-67 10-29-8Z" fill="#ffd455" />
          <path d="m62 169 67-10-3 20-66 8c-7 0-8-14 2-18Z" fill="#fff3d7" />
          <path d="m63 175 60-9m-62 15 63-10" stroke="#dfcdad" />
          <path
            d="m48 134 50-7 35 7-4 22-68 9c-12 1-19-9-18-18 0-6 2-10 5-13Z"
            fill="url(#teacher-book-blue)"
          />
          <path d="m49 133 49-7 35 8-65 9-19-10Z" fill="#528afa" />
          <path d="m71 145 59-9-2 17-59 9c-6 0-5-13 2-17Z" fill="#f1f6ff" />
          <path d="m72 150 54-9m-55 14 54-8" stroke="#c6d6f3" />
        </svg>
      </header>

      <section
        class="class-panel create-panel"
        aria-labelledby="create-heading"
      >
        <div class="panel-heading">
          <span class="class-icon" aria-hidden="true">+</span>
          <h2 id="create-heading">Create a class</h2>
        </div>

        <form class="create-form" @submit.prevent="createClass">
          <label for="class-name">Class name</label>

          <div class="form-row">
            <input
              id="class-name"
              v-model="className"
              type="text"
              placeholder="Class 11 Section B"
              minlength="2"
              maxlength="100"
              :disabled="isCreating"
              required
            />

            <button
              type="submit"
              class="primary-button"
              :disabled="isCreating || isLoading"
            >
              {{ isCreating ? "Creating..." : "Create class" }}
            </button>
          </div>

          <p v-if="createError" class="error-message" role="alert">
            {{ createError }}
          </p>

          <p v-if="successMessage" class="success-message" role="status">
            {{ successMessage }}
          </p>
        </form>
      </section>

      <section
        class="class-panel classes-panel"
        aria-labelledby="class-heading"
        :aria-busy="isLoading"
      >
        <div class="panel-heading">
          <span class="class-icon" aria-hidden="true">▤</span>

          <div>
            <h2 id="class-heading">Your classes</h2>
            <p>Students can join these classes using a join code.</p>
          </div>
        </div>

        <p v-if="isLoading" class="status-note" role="status">
          Loading your classes...
        </p>

        <div v-else-if="loadError" class="status-note">
          <p class="error-message" role="alert">{{ loadError }}</p>

          <button
            type="button"
            class="secondary-button"
            :disabled="isCreating"
            @click="loadClasses"
          >
            Try again
          </button>
        </div>

        <div v-else-if="visibleClasses.length === 0" class="empty-state">
          <h3>Create your first class</h3>
          <p>
            Create a class above, then share its join code with your students.
          </p>
        </div>

        <TransitionGroup v-else name="class-card" tag="div" class="class-grid">
          <article
            v-for="(classroom, index) in visibleClasses"
            :key="classroom.id"
            class="class-card"
            :class="{ 'has-classroom-art': index === 0 }"
          >
            <div class="class-card-header">
              <span class="class-icon" aria-hidden="true">▤</span>
              <h3>{{ classroom.name }}</h3>
            </div>

            <div class="class-card-body">
              <div>
                <div class="join-code">
                  <span>JOIN CODE</span>

                  <div class="join-code-row">
                    <code>{{ classroom.join_code }}</code>

                    <button
                      type="button"
                      class="copy-button"
                      :aria-label="`Copy join code ${classroom.join_code}`"
                      @click="copyJoinCode(classroom.join_code)"
                    >
                      {{
                        copiedCode === classroom.join_code ? "Copied!" : "Copy"
                      }}
                    </button>
                  </div>
                </div>

                <p class="card-note">Share this code with your students.</p>
              </div>

              <button
                type="button"
                class="analytics-button"
                @click="viewClassAnalytics(classroom.id)"
              >
                View analytics <span aria-hidden="true"></span>
              </button>
            </div>
            <img
              v-if="index === 0"
              src="/teacher-classroom.webp"
              class="classroom-art"
              alt=""
              width="850"
              height="567"
            />
          </article>
        </TransitionGroup>
      </section>
    </div>

    <aside class="teacher-rail" aria-label="Schedule and upcoming events">
      <section aria-labelledby="teacher-schedule-heading">
        <div class="rail-heading">
          <h2 id="teacher-schedule-heading">My schedule</h2>
          <RouterLink
            v-if="calendarRoute"
            class="rail-link"
            :to="calendarRoute"
          >
            Open calendar
          </RouterLink>
          <button
            v-else
            type="button"
            class="rail-link"
            @click="calendarOffset = 0"
          >
            Today
          </button>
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
            <span aria-live="polite">{{
              monthFormatter.format(calendarMonth)
            }}</span>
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
              v-for="weekday in calendarWeekdays"
              :key="weekday"
              class="calendar-weekday"
            >
              {{ weekday }}
            </span>
            <component
              :is="calendarRoute ? RouterLink : 'span'"
              v-for="day in calendarDays"
              :key="day.key"
              :to="calendarRoute || undefined"
              class="calendar-date"
              :class="{ 'outside-month': !day.inMonth, 'is-today': day.today }"
              :aria-label="day.label"
              :aria-current="day.today ? 'date' : undefined"
            >
              {{ day.number }}
            </component>
          </div>
        </div>
      </section>

      <section
        aria-labelledby="teacher-events-heading"
        :aria-busy="scheduleLoading"
      >
        <div class="rail-heading">
          <h2 id="teacher-events-heading">Upcoming events</h2>
          <RouterLink
            v-if="calendarRoute"
            class="rail-link"
            :to="calendarRoute"
          >
            Open calendar
          </RouterLink>
        </div>
        <p class="rail-note">Next 30 days</p>
        <p v-if="scheduleLoading" class="event-message" role="status">
          Loading events…
        </p>
        <p v-else-if="scheduleError" class="event-message" role="status">
          {{ scheduleError }}
        </p>
        <p v-else-if="!upcomingEvents.length" class="event-message">
          No upcoming events.
        </p>

        <div v-if="upcomingEvents.length" class="event-list">
          <article
            v-for="event in upcomingEvents"
            :key="event.key"
            class="event-card"
            :class="event.tone"
          >
            <span class="event-icon" aria-hidden="true">▦</span>
            <div>
              <h3>{{ event.title }}</h3>
              <p>{{ event.label }}</p>
              <time :datetime="event.starts_at">{{
                dateFormatter.format(new Date(event.starts_at))
              }}</time>
            </div>
          </article>
        </div>
      </section>
    </aside>
  </section>
</template>

<style scoped>
.teacher-dashboard {
  display: grid;
  gap: 1.75rem;
  min-width: 0;
}

.eyebrow {
  margin: 0 0 0.65rem;
  color: var(--accent-color);
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.1em;
}

h1 {
  margin: 0;
  color: var(--text-primary);
  font-size: clamp(1.75rem, 4vw, 2.5rem);
  line-height: 1.2;
  overflow-wrap: anywhere;
}

.intro,
.panel-description {
  margin: 0.85rem 0 0;
  color: var(--text-secondary);
  line-height: 1.7;
}

.class-panel {
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 1.1rem;
  padding: 1.5rem;
  background: var(--surface-color);
}

.panel-heading {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.class-icon {
  display: grid;
  flex: 0 0 auto;
  width: 2.75rem;
  height: 2.75rem;
  place-items: center;
  border-radius: 0.8rem;
  background: var(--nav-hover);
  color: var(--accent-color);
  font-size: 1.5rem;
}

h2,
h3 {
  margin: 0;
  color: var(--text-primary);
}

h2 {
  font-size: 1.15rem;
}

h3 {
  font-size: 1rem;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.panel-heading p {
  margin: 0.35rem 0 0;
  color: var(--text-secondary);
  font-size: 0.9rem;
  line-height: 1.5;
}

.create-form {
  display: grid;
  gap: 0.7rem;
  margin-top: 1.25rem;
}

.create-form label {
  color: var(--text-primary);
  font-size: 0.9rem;
  font-weight: 700;
}

.form-row {
  display: flex;
  gap: 0.75rem;
}

input,
button {
  font: inherit;
}

input {
  flex: 1;
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  border: 1px solid var(--border-color);
  border-radius: 0.7rem;
  padding: 0.85rem 0.9rem;
  background: var(--page-background);
  color: var(--text-primary);
}

input:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 2px;
}

button {
  border: 1px solid transparent;
  border-radius: 0.7rem;
  padding: 0.85rem 1rem;
  cursor: pointer;
  font-weight: 700;
  transition:
    background-color 0.2s ease,
    transform 0.2s ease;
}

.primary-button {
  background: var(--accent-color);
  color: var(--surface-color);
  white-space: nowrap;
}

.primary-button:hover:not(:disabled) {
  background: var(--accent-hover);
}

.secondary-button {
  border-color: var(--border-color);
  background: var(--nav-hover);
  color: var(--accent-color);
}

button:active:not(:disabled) {
  transform: scale(0.97);
}

button:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.65;
}

.error-message,
.success-message {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.6;
}

.error-message {
  color: #dc2626;
}

.success-message {
  color: var(--accent-color);
}

.status-note,
.empty-state {
  margin-top: 1.5rem;
  color: var(--text-secondary);
  line-height: 1.7;
}

.status-note .secondary-button {
  margin-top: 0.75rem;
}

.empty-state {
  border: 1px dashed var(--border-color);
  border-radius: 0.85rem;
  padding: 1.5rem;
  background: var(--page-background);
}

.empty-state p {
  margin: 0.65rem 0 0;
}

.class-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
  gap: 1rem;
  margin-top: 1.5rem;
}

.class-card {
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 0.85rem;
  padding: 1.25rem;
  background: var(--page-background);
}

.join-code {
  display: grid;
  gap: 0.5rem;
  margin-top: 1.25rem;
}

.join-code span {
  color: var(--text-secondary);
  font-size: 0.7rem;
  font-weight: 800;
  letter-spacing: 0.1em;
}

.join-code code {
  width: fit-content;
  border: 1px solid var(--border-color);
  border-radius: 0.5rem;
  padding: 0.5rem 0.7rem;
  background: var(--surface-color);
  color: var(--accent-color);
  font-size: 1.1rem;
  font-weight: 800;
  letter-spacing: 0.12em;
  user-select: all;
}
.join-code-row {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  min-width: 0;
}

.copy-button {
  flex: 0 0 auto;
  border: 1px solid var(--border-color);
  border-radius: 0.5rem;
  padding: 0.5rem 0.7rem;
  background: var(--surface-color);
  color: var(--accent-color);
  font-size: 0.85rem;
}

.card-note {
  margin: 1rem 0 0;
  color: var(--text-secondary);
  font-size: 0.85rem;
  line-height: 1.6;
}

.class-card-enter-active,
.class-card-move {
  transition:
    opacity 0.35s ease,
    transform 0.35s ease;
}

.class-card-enter-from {
  opacity: 0;
  transform: translateY(10px);
}

@media (max-width: 540px) {
  .class-panel,
  .empty-state {
    padding: 1rem;
  }

  .form-row {
    flex-direction: column;
  }
}

@media (prefers-reduced-motion: reduce) {
  button,
  .class-card-enter-active,
  .class-card-move {
    transition: none;
  }
}
.analytics-button {
  width: 100%;
  margin-top: 1rem;
  border-color: var(--border-color);
  background: var(--surface-color);
  color: var(--accent-color);
}

.analytics-button:hover {
  background: var(--nav-hover);
}
.teacher-dashboard button {
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.teacher-dashboard .primary-button {
  background: #2450db;
  color: #fff;
}

.teacher-dashboard .primary-button:hover:not(:disabled) {
  background: #1d3fb8;
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.teacher-dashboard .copy-button:hover:not(:disabled),
.teacher-dashboard .secondary-button:hover:not(:disabled) {
  border-color: #2450db;
  background: var(--nav-hover);
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.teacher-dashboard .analytics-button {
  border-color: #7c3aed;
  background: transparent;
  color: #7c3aed;
}

.teacher-dashboard .analytics-button:hover:not(:disabled) {
  background: rgb(124 58 237 / 10%);
  color: #7c3aed;
  box-shadow: 0 0.6rem 1rem rgb(124 58 237 / 20%);
  transform: translateY(-2px);
}

.teacher-dashboard .analytics-button:focus-visible {
  outline-color: #7c3aed;
}

.teacher-dashboard button:active:not(:disabled) {
  transform: scale(0.98);
}

/* Dashboard layout and presentation */
.teacher-dashboard {
  grid-template-columns: minmax(0, 2.25fr) minmax(17rem, 1fr);
  align-items: start;
  gap: clamp(1.1rem, 2.4vw, 2.5rem);
  max-width: 90rem;
  margin-inline: auto;
  color: var(--text-primary);
}

.teacher-main,
.teacher-rail {
  display: grid;
  align-content: start;
  gap: 1.15rem;
  min-width: 0;
}

.teacher-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(9rem, 36%);
  align-items: center;
  min-height: 14rem;
  gap: 0.75rem;
  padding: clamp(1.65rem, 3vw, 2.4rem) clamp(1.25rem, 2.5vw, 2rem);
  border: 1px solid #1268ef;
  border-radius: 1.2rem;
  background: linear-gradient(110deg, #0646f5, #168cf7);
}

.teacher-hero .eyebrow,
.teacher-hero-title {
  color: #facc15;
}

.teacher-hero-title {
  margin: 0 0 1rem;
  font-size: clamp(1.25rem, 2.55vw, 2rem);
  font-weight: 800;
  line-height: 1.2;
}

.teacher-hero h1,
.teacher-hero .intro {
  color: #fff;
}

.teacher-hero .intro {
  font-size: 0.9rem;
}

.teacher-hero-art {
  display: block;
  width: 100%;
  height: auto;
}

.create-panel {
  padding: clamp(1rem, 2vw, 1.35rem);
}

.create-panel .class-icon {
  background: #e6ecff;
  color: #2450db;
}

.create-panel .create-form {
  margin-top: 0.85rem;
}

.classes-panel {
  padding: 0;
  border: 0;
  background: transparent;
}

.classes-panel .class-grid {
  margin-top: 0.95rem;
}

.teacher-dashboard .class-card {
  position: relative;
  padding: 0;
  border-radius: 1rem;
  background: var(--surface-color);
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.teacher-dashboard .class-card-enter-active,
.teacher-dashboard .class-card-move {
  transition:
    opacity 0.35s ease,
    transform 0.35s ease;
}

.class-card-header {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  padding: 0.75rem 1rem;
  border-radius: 1rem 1rem 0 0;
  background: var(--nav-hover);
}

.class-card-body {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.85rem;
  padding: 0.85rem 1rem;
}

.class-card-body .join-code,
.class-card-body .analytics-button {
  margin-top: 0;
}

.class-card-body .card-note {
  margin-top: 0.5rem;
}

.class-card-body .analytics-button {
  width: auto;
  max-width: 100%;
}

.teacher-dashboard .class-card button {
  transition:
    border-color 0.18s ease,
    background-color 0.18s ease,
    box-shadow 0.18s ease,
    transform 0.18s ease;
}

.teacher-dashboard .class-card:hover {
  border-color: color-mix(
    in srgb,
    var(--accent-color) 55%,
    var(--border-color)
  );
  box-shadow: 0 0.9rem 1.8rem rgb(15 23 42 / 10%);
  transform: translateY(-2px);
}

.teacher-dashboard .class-card button:hover:not(:disabled) {
  transform: translateX(3px);
}

.teacher-dashboard .class-card button:active:not(:disabled) {
  transform: scale(0.98);
}

.rail-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-bottom: 0.75rem;
}

.rail-heading h2 {
  font-size: 1.25rem;
  line-height: 1.25;
}

.teacher-dashboard .rail-link {
  padding: 0.3rem;
  border: 0;
  background: transparent;
  color: var(--accent-color);
  font: inherit;
  font-size: 0.8rem;
  font-weight: 750;
  text-decoration: none;
}

.rail-link:hover {
  text-decoration: underline;
}

.mini-calendar {
  padding: 0.9rem;
  border: 1px solid var(--border-color);
  border-radius: 1rem;
  background: var(--surface-color);
}

.calendar-month-heading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.65rem;
  margin-bottom: 0.6rem;
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.teacher-dashboard .calendar-nav {
  width: 2rem;
  height: 2rem;
  padding: 0;
  background: transparent;
  color: var(--text-secondary);
  font-size: 1.25rem;
}

.teacher-dashboard .calendar-nav:hover {
  background: var(--nav-hover);
  color: var(--accent-color);
}

.calendar-dates {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 0.2rem;
}

.calendar-weekday,
.calendar-date {
  display: grid;
  min-width: 0;
  height: clamp(1.65rem, 3.6dvh, 2.5rem);
  place-items: center;
  font-size: 0.75rem;
}

.calendar-weekday {
  color: var(--accent-color);
  font-weight: 750;
}

.calendar-date.outside-month {
  color: var(--text-secondary);
}

.calendar-date.is-today {
  border-radius: 0.6rem;
  background: #0867f9;
  color: #fff;
  font-weight: 800;
}

.rail-note,
.event-card p,
.event-card time,
.event-message {
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.rail-note {
  margin: 0 0 0.75rem;
}

.event-list {
  display: grid;
  gap: 0.55rem;
}

.event-card,
.event-message {
  border: 1px solid var(--border-color);
  border-radius: 0.85rem;
  padding: 0.75rem;
  background: var(--surface-color);
}

.event-card {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  background: color-mix(in srgb, var(--surface-color) 93%, var(--event-accent));
}

.event-card.sky {
  --event-accent: #338de5;
}

.event-card.mint {
  --event-accent: #1caa76;
}

.event-card.lavender {
  --event-accent: #9963ee;
}

.event-icon {
  display: grid;
  flex: 0 0 2.3rem;
  height: 2.3rem;
  place-items: center;
  border-radius: 0.65rem;
  color: var(--text-primary);
  background: color-mix(in srgb, var(--surface-color) 75%, var(--event-accent));
}

.event-card p {
  margin: 0.15rem 0;
}

.event-message {
  margin: 0 0 0.6rem;
}

@media (max-width: 980px) {
  .teacher-dashboard {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 540px) {
  .teacher-hero {
    grid-template-columns: minmax(0, 1fr);
  }

  .teacher-hero-art {
    display: none;
  }
}

@media (min-width: 981px) {
  :global(.has-sidebar:has(.teacher-dashboard) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    padding: 1rem clamp(1rem, 1.7vw, 1.5rem);
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.teacher-dashboard) .app-topbar) {
    position: relative;
    flex-shrink: 0;
    margin-bottom: 0.65rem;
  }

  :global(.has-sidebar:has(.teacher-dashboard) .page-transition-wrapper) {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-height: 0;
  }

  .teacher-dashboard {
    flex: 1;
    width: 100%;
    min-height: 0;
    grid-template-rows: minmax(0, 1fr);
    align-items: stretch;
  }

  .teacher-main,
  .teacher-rail {
    min-height: 0;
    overflow-y: auto;
    overscroll-behavior-y: contain;
    padding: 0.25rem;
  }

  .calendar-weekday,
  .calendar-date {
    height: clamp(1.65rem, 3.3dvh, 2.3rem);
  }

  .event-card,
  .event-message {
    padding-block: 0.65rem;
  }
}

@media (min-width: 981px) and (max-height: 850px) {
  .teacher-main,
  .teacher-rail {
    gap: 0.75rem;
  }

  .teacher-hero {
    min-height: 0;
    padding: 1.3rem 1.1rem;
  }

  .teacher-hero h1 {
    font-size: clamp(1.45rem, 2.35vw, 2rem);
  }

  .teacher-hero-title {
    margin-bottom: 0.55rem;
    font-size: clamp(1.1rem, 1.85vw, 1.65rem);
  }

  .teacher-hero .intro {
    margin-top: 0.45rem;
  }

  .teacher-hero-art {
    max-height: 8.5rem;
  }

  .create-panel,
  .mini-calendar {
    padding: 0.75rem 0.9rem;
  }

  .create-panel .create-form,
  .classes-panel .class-grid {
    margin-top: 0.65rem;
  }

  .class-card-header,
  .class-card-body {
    padding-block: 0.6rem;
  }

  .calendar-weekday,
  .calendar-date {
    height: 1.45rem;
  }

  .event-card,
  .event-message {
    padding: 0.55rem 0.7rem;
  }
}
.teacher-dashboard .teacher-hero,
.teacher-dashboard .create-panel,
.teacher-dashboard .mini-calendar,
.teacher-dashboard .event-card,
.teacher-dashboard .class-card:not(.class-card-enter-active, .class-card-move) {
  transition:
    transform 0.4s ease-in-out,
    box-shadow 0.4s ease-in-out;
}

.teacher-dashboard .teacher-hero:hover,
.teacher-dashboard .create-panel:hover,
.teacher-dashboard .mini-calendar:hover,
.teacher-dashboard .event-card:hover,
.teacher-dashboard .class-card:hover {
  transform: translateY(-6px);
  box-shadow: 0 0.55rem 1.15rem rgb(30 64 175 / 13%);
}

.teacher-main,
.teacher-rail {
  padding: 0.5rem 0.5rem 0;
}

.teacher-dashboard .class-card.has-classroom-art {
  grid-column: 1 / -1;
  background: linear-gradient(
    120deg,
    var(--surface-color),
    color-mix(in srgb, var(--surface-color) 77%, #a995f0)
  );
}

.has-classroom-art .class-card-header,
.has-classroom-art .class-card-body {
  position: relative;
  z-index: 1;
  width: 53%;
  box-sizing: border-box;
}

.has-classroom-art .class-card-header {
  background: transparent;
}

.has-classroom-art .class-card-body {
  display: grid;
  justify-content: start;
}

.has-classroom-art .analytics-button {
  justify-self: start;
}

.classroom-art {
  position: absolute;
  inset-block: 0;
  inset-inline-end: 0.35rem;
  width: 48%;
  height: 100%;
  object-fit: contain;
  object-position: right center;
  pointer-events: none;
}

.calendar-date {
  border-radius: 0.6rem;
  text-decoration: none;
}

.calendar-date:hover,
.calendar-date:focus-visible {
  outline: 1px solid var(--accent-color);
  outline-offset: -1px;
}

.event-list .event-card {
  border-inline-start: 4px solid var(--event-accent);
}

.event-list .event-card:nth-child(2) {
  --event-accent: #1caa76;
}

.event-list .event-card:nth-child(3) {
  --event-accent: #e8a42c;
}

@media (max-width: 540px) {
  .has-classroom-art .class-card-header,
  .has-classroom-art .class-card-body {
    width: 100%;
  }

  .classroom-art {
    position: static;
    display: block;
    width: 100%;
    height: auto;
    max-height: 11rem;
    object-position: center;
  }
}
</style>

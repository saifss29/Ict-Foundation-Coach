<script setup>
import { computed, onMounted, ref } from "vue";
import { RouterLink, RouterView, useRoute, useRouter } from "vue-router";
import { useStore } from "vuex";
import NotificationPanel from "./components/NotificationPanel.vue";
import ConfirmDialog from "./components/ConfirmDialog.vue";
import SidebarIcon from "./components/SidebarIcon.vue";

const router = useRouter();
const route = useRoute();
const store = useStore();

const showAppHeader = computed(() => {
  return ![
    "login",
    "register",
    "forgot-password",
    "reset-password",
    "verify-email",
  ].includes(route.name);
});

const logoutError = ref("");
const isSidebarExpanded = ref(true);
const shouldAnimateRoute = ref(false);

onMounted(() => {
  shouldAnimateRoute.value = true;
});

const savedTheme = localStorage.getItem("ict-coach-theme");
const theme = ref(savedTheme === "dark" ? "dark" : "light");

const isAuthenticated = computed(() => {
  return store.getters["auth/isAuthenticated"];
});

const currentUser = computed(() => {
  return store.state.auth.currentUser;
});
const isTeacher = computed(() => {
  return store.getters["auth/isTeacher"];
});

const isStudent = computed(() => {
  return store.getters["auth/isStudent"];
});

const dashboardPath = computed(() => {
  return isTeacher.value ? "/teacher" : "/dashboard";
});

const accountLabel = computed(() => {
  return isTeacher.value ? "TEACHER" : "STUDENT";
});

function toggleTheme() {
  theme.value = theme.value === "light" ? "dark" : "light";

  localStorage.setItem("ict-coach-theme", theme.value);
}

async function logout() {
  logoutError.value = "";

  try {
    await store.dispatch("auth/logout");
    router.push("/login");
  } catch (error) {
    logoutError.value = error.message;
  }
}
const sidebarLinks = computed(() => {
  const links = [];

  if (isTeacher.value) {
    links.push(
      {
        label: "Dashboard",
        icon: "dashboard",
        to: "/teacher",
      },
      {
        label: "Teacher Quizzes",
        icon: "quizzes",
        to: { name: "teacher-quizzes" },
      },
      {
        label: "Learning Assignments",
        icon: "written",
        to: { name: "teacher-learning-assignments" },
      },
    );
  } else if (isStudent.value) {
    links.push(
      {
        label: "Dashboard",
        icon: "dashboard",
        to: { name: "student-dashboard" },
      },
      {
        label: "Tutor",
        icon: "tutor",
        to: "/",
      },
      {
        label: "Quiz Practice",
        icon: "practice",
        to: { name: "quiz-practice" },
      },
      {
        label: "My Classes",
        icon: "classes",
        to: "/classes",
      },
      {
        label: "Assigned Quizzes",
        icon: "quizzes",
        to: { name: "student-assignments" },
      },
      {
        label: "Written & Practical",
        icon: "written",
        to: { name: "student-learning-assignments" },
      },
      {
        label: "Offline Exam Results",
        icon: "results",
        to: { name: "student-exam-results" },
      },
      {
        label: "Progress",
        icon: "progress",
        to: "/progress",
      },
      {
        label: "Feedback",
        icon: "feedback",
        to: "/feedback",
      },
      {
        label: "Parent Reports",
        icon: "parents",
        to: { name: "parent-report-settings" },
      },
    );
  } else if (!isAuthenticated.value) {
    links.push(
      {
        label: "Log in",
        icon: "login",
        to: "/login",
      },
      {
        label: "Register",
        icon: "register",
        to: "/register",
      },
    );
  }

  if (isAuthenticated.value && (isStudent.value || isTeacher.value)) {
    links.push(
      {
        label: "Calendar",
        icon: "calendar",
        to: { name: "calendar" },
      },
      {
        label: "Messages",
        icon: "messages",
        to: { name: "messages" },
      },
    );
  }

  return links;
});
</script>

<template>
  <div
    class="app-shell"
    :class="{
      'dark-theme': theme === 'dark',
      'has-sidebar': showAppHeader,
      'sidebar-expanded': isSidebarExpanded,
    }"
  >
    <aside
      v-if="showAppHeader"
      class="app-sidebar"
      :class="{ 'teacher-sidebar': isTeacher }"
      @mouseenter="isSidebarExpanded = true"
      @mouseleave="isSidebarExpanded = false"
    >
      <RouterLink :to="dashboardPath" class="brand">
        <span class="brand-icon">&lt;/&gt;</span>

        <span class="brand-text">
          <span class="app-label">ICT FOUNDATION COACH</span>
          <strong>Learning Space</strong>
        </span>
      </RouterLink>

      <nav class="sidebar-nav" aria-label="Main navigation">
        <RouterLink
          v-for="link in sidebarLinks"
          :key="link.label"
          :to="link.to"
          class="sidebar-link"
          :aria-label="link.label"
          :title="link.label"
        >
          <span class="nav-icon" aria-hidden="true">
            <SidebarIcon :name="link.icon" />
          </span>

          <span class="nav-label">{{ link.label }}</span>
        </RouterLink>
      </nav>

      <div class="sidebar-bottom">
        <RouterLink
          v-if="isTeacher"
          :to="{ name: 'teacher-pricing' }"
          class="sidebar-link"
          aria-label="Plans & Pricing"
          title="Plans & Pricing"
        >
          <span class="nav-icon" aria-hidden="true">
            <SidebarIcon name="pricing" />
          </span>
          <span class="nav-label">Plans &amp; Pricing</span>
        </RouterLink>
        <button
          type="button"
          class="sidebar-action"
          :aria-pressed="theme === 'dark'"
          :aria-label="theme === 'dark' ? 'Light mode' : 'Dark mode'"
          :title="theme === 'dark' ? 'Light mode' : 'Dark mode'"
          @click="toggleTheme"
        >
          <span class="sidebar-action-icon" aria-hidden="true">
            <SidebarIcon :name="theme === 'dark' ? 'sun' : 'moon'" />
          </span>

          <span class="sidebar-action-label">
            {{ theme === "dark" ? "Light mode" : "Dark mode" }}
          </span>
        </button>

        <button
          v-if="isAuthenticated"
          type="button"
          class="sidebar-action logout-button"
          aria-label="Log out"
          title="Log out"
          @click="logout"
        >
          <span class="sidebar-action-icon" aria-hidden="true">
            <SidebarIcon name="logout" />
          </span>

          <span class="sidebar-action-label">Log out</span>
        </button>

        <p v-if="logoutError" class="logout-error">
          {{ logoutError }}
        </p>
      </div>
    </aside>

    <main
      class="app-content"
      :class="{ 'pricing-content': route.name === 'teacher-pricing' }"
    >
      <div v-if="showAppHeader && isAuthenticated" class="app-topbar">
        <div class="topbar-account">
          <span class="topbar-avatar" aria-hidden="true">
            {{ currentUser?.name?.charAt(0)?.toUpperCase() || "S" }}
          </span>

          <div class="topbar-user">
            <strong>{{ currentUser?.name }}</strong>
            <small>{{ accountLabel }}</small>
          </div>
        </div>

        <NotificationPanel :key="currentUser?.id" />
      </div>

      <div class="page-transition-wrapper">
        <RouterView v-slot="{ Component, route: currentRoute }">
          <Transition name="page" mode="out-in" :css="shouldAnimateRoute">
            <component
              :is="Component"
              :key="
                ['login', 'register'].includes(currentRoute.name)
                  ? 'auth-screen'
                  : currentRoute.fullPath
              "
            />
          </Transition>
        </RouterView>
      </div>
    </main>

    <ConfirmDialog />
  </div>
</template>
<style scoped>
.app-shell {
  --page-background: #f5f7ff;
  --header-background: #ffffff;
  --surface-color: #ffffff;
  --text-primary: #172554;
  --text-secondary: #64748b;
  --border-color: #dbe5ff;
  --accent-color: #1d4ed8;
  --accent-hover: #1e40af;
  --nav-hover: #eaf0ff;

  min-height: 100vh;
  background: var(--page-background);
  color: var(--text-primary);
  transition:
    background-color 0.25s ease,
    color 0.25s ease;
}

.app-shell.has-sidebar {
  display: grid;
  min-width: 0;
  grid-template-columns: 4.75rem minmax(0, 1fr);
  transition: grid-template-columns 0.75s ease;
}

.app-shell.has-sidebar.sidebar-expanded {
  grid-template-columns: 16rem minmax(0, 1fr);
}

.dark-theme {
  --page-background: #071226;
  --header-background: #0d1b35;
  --surface-color: #132442;
  --text-primary: #f8fafc;
  --text-secondary: #b7c5dc;
  --border-color: #263d64;
  --accent-color: #77a5ff;
  --accent-hover: #a8c4ff;
  --nav-hover: #1b3156;
}

.app-sidebar {
  position: sticky;
  top: 0;
  display: flex;
  min-height: 100vh;
  overflow: hidden;
  flex-direction: column;
  padding: 1.5rem 1rem;
  background: #1428bd;
  color: white;
  box-shadow: 0.75rem 0 2rem rgb(15 23 42 / 8%);
}

.dark-theme .app-sidebar {
  background: #0b1b63;
}

.brand {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0;
  width: 100%;
  box-sizing: border-box;
  padding: 0.35rem 0 2rem;
  color: white;
  text-decoration: none;
  white-space: nowrap;
}

.sidebar-expanded .brand {
  justify-content: flex-start;
  gap: 0.75rem;
  padding: 0.35rem 0.5rem 2rem;
}

.brand-icon {
  display: grid;
  width: 2.6rem;
  height: 2.6rem;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 0.8rem;
  background: #facc15;
  color: #172554;
  font-size: 0.78rem;
  font-weight: 900;
}

.brand-text {
  display: grid;
  gap: 0.18rem;
}

.app-label {
  color: rgb(255 255 255 / 72%);
  font-size: 0.62rem;
  font-weight: 800;
  letter-spacing: 0.09em;
}

.brand strong {
  font-size: 0.98rem;
}

.sidebar-nav {
  display: grid;
  gap: 0.45rem;
}

.sidebar-link,
.sidebar-action {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0;
  width: 100%;
  box-sizing: border-box;
  border: 0;
  border-radius: 0.75rem;
  padding: 0.8rem 0.85rem;
  color: rgb(255 255 255 / 80%);
  background: transparent;
  cursor: pointer;
  font: inherit;
  font-size: 0.94rem;
  font-weight: 700;
  text-align: left;
  text-decoration: none;
  white-space: nowrap;
  transition:
    color 0.2s ease,
    background-color 0.2s ease,
    transform 0.2s ease;
}

.sidebar-expanded .sidebar-link,
.sidebar-expanded .sidebar-action {
  justify-content: flex-start;
  gap: 0.75rem;
}

.sidebar-link:hover,
.sidebar-link.router-link-active,
.sidebar-action:hover {
  color: #ffffff;
  background: rgb(255 255 255 / 17%);
  transform: translateX(3px);
}

.sidebar-link.router-link-active {
  background: #ffffff;
  color: #1d4ed8;
  box-shadow: 0 0.6rem 1.2rem rgb(15 23 42 / 16%);
}

.nav-icon,
.sidebar-action-icon {
  display: grid;
  width: 1.25rem;
  flex: 0 0 1.25rem;
  place-items: center;
  color: #facc15;
  font-size: 1.15rem;
  font-weight: 800;
}

.sidebar-link.router-link-active .nav-icon {
  color: #1d4ed8;
}

.brand-text,
.nav-label,
.sidebar-action-label,
.user-details {
  max-width: 0;
  overflow: hidden;
  opacity: 0;
  transform: translateX(-0.45rem);
  white-space: nowrap;
  transition:
    max-width 0.35s ease,
    opacity 0.2s ease,
    transform 0.3s ease;
}

.sidebar-expanded .brand-text,
.sidebar-expanded .nav-label,
.sidebar-expanded .sidebar-action-label,
.sidebar-expanded .user-details {
  max-width: 13rem;
  opacity: 1;
  transform: translateX(0);
}

.sidebar-bottom {
  display: grid;
  gap: 0.65rem;
  margin-top: auto;
}

.user-summary {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0;
  margin-bottom: 0.35rem;
  padding: 0.8rem 0;
  border-top: 1px solid rgb(255 255 255 / 18%);
  white-space: nowrap;
}

.sidebar-expanded .user-summary {
  justify-content: flex-start;
  gap: 0.7rem;
  padding: 0.8rem 0.45rem;
}

.user-avatar {
  display: grid;
  width: 2rem;
  height: 2rem;
  flex: 0 0 2rem;
  place-items: center;
  border-radius: 50%;
  background: #facc15;
  color: #172554;
  font-size: 0.85rem;
  font-weight: 900;
}

.user-summary small,
.user-summary strong {
  display: block;
}

.user-summary small {
  color: rgb(255 255 255 / 60%);
  font-size: 0.62rem;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.user-summary strong {
  max-width: 10rem;
  overflow: hidden;
  margin-top: 0.15rem;
  font-size: 0.85rem;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.logout-button {
  color: #fecaca;
}

.logout-button:hover {
  color: #ffffff;
  background: rgb(220 38 38 / 75%);
}

.logout-error {
  margin: 0;
  color: #fecaca;
  font-size: 0.78rem;
  line-height: 1.4;
}

.app-content {
  width: min(100%, 1120px);
  margin: 0 auto;
  padding: 1.5rem;
}

.has-sidebar .app-content {
  width: 100%;
  max-width: 1440px;
  min-width: 0;
  box-sizing: border-box;
  margin: 0;
  padding: 2rem;
}

.page-transition-wrapper {
  position: relative;
  min-width: 0;
}

@media (max-width: 780px) {
  .app-shell.has-sidebar,
  .app-shell.has-sidebar.sidebar-expanded {
    display: block;
  }

  .app-sidebar {
    position: sticky;
    z-index: 10;
    min-height: auto;
    overflow: visible;
    padding: 0.8rem 1rem;
  }

  .brand,
  .sidebar-expanded .brand {
    justify-content: flex-start;
    gap: 0.75rem;
    padding: 0.2rem 0.35rem 0.85rem;
  }

  .sidebar-nav {
    display: flex;
    overflow-x: auto;
    padding-bottom: 0.15rem;
  }

  .sidebar-link,
  .sidebar-action,
  .sidebar-expanded .sidebar-link,
  .sidebar-expanded .sidebar-action {
    justify-content: flex-start;
    gap: 0.75rem;
    width: auto;
    flex: 0 0 auto;
  }

  .brand-text,
  .nav-label,
  .sidebar-action-label,
  .user-details {
    max-width: 13rem;
    opacity: 1;
    transform: none;
  }

  .sidebar-bottom {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    margin-top: 0.65rem;
  }

  .user-summary {
    display: none;
  }

  .has-sidebar .app-content {
    padding: 1.25rem;
  }
}
.app-topbar {
  position: relative;
  z-index: 20;
  display: flex;
  justify-content: flex-end;
  min-width: 0;
  margin-bottom: 1rem;
}
@media (min-width: 781px) {
  .app-shell.has-sidebar {
    align-items: start;
  }

  .app-sidebar {
    height: 100dvh;
    min-height: 0;
    padding: 0.75rem;
    overflow-y: auto;
  }

  .brand,
  .sidebar-expanded .brand {
    padding-bottom: 0.65rem;
  }

  .sidebar-nav {
    gap: 0.2rem;
  }

  .sidebar-link,
  .sidebar-action {
    padding: 0.45rem 0.6rem;
    font-size: 0.82rem;
    line-height: 1.25;
  }

  .sidebar-bottom {
    gap: 0.3rem;
    padding-top: 0.5rem;
  }

  .user-summary,
  .sidebar-expanded .user-summary {
    padding-block: 0.45rem;
    margin-bottom: 0;
  }

  .has-sidebar .app-content {
    padding: 1rem;
  }

  .app-topbar {
    margin-bottom: 0.5rem;
  }
}
.app-topbar {
  align-items: center;
  gap: 1rem;
}

.topbar-account {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  min-width: 0;
}

.topbar-avatar {
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  width: 2.5rem;
  height: 2.5rem;
  border: 1px solid #edca46;
  border-radius: 50%;
  background: #facc15;
  color: #172554;
  font-size: 1rem;
  font-weight: 850;
}

.topbar-user {
  display: grid;
  gap: 0.1rem;
  min-width: 0;
}

.topbar-user strong {
  max-width: 15rem;
  overflow: hidden;
  color: var(--text-primary);
  font-size: 0.85rem;
  font-weight: 750;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.topbar-user small {
  color: var(--text-secondary);
  font-size: 0.6rem;
  font-weight: 750;
  letter-spacing: 0.08em;
}

@media (max-width: 540px) {
  .app-topbar {
    gap: 0.75rem;
  }

  .topbar-user strong {
    max-width: 10rem;
    font-size: 0.78rem;
  }
}
@media (min-width: 781px) {
  .app-sidebar {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    padding: 0.75rem;
    overflow: hidden;
  }

  .brand,
  .sidebar-expanded .brand {
    flex-shrink: 0;
    min-height: 0;
    padding-top: 0;
    padding-bottom: 0.85rem;
    margin-bottom: 0.75rem;
  }

  .sidebar-nav {
    display: grid;
    flex: 1;
    min-height: 0;
    grid-auto-rows: minmax(0, 1fr);
    gap: 0.15rem;
    padding-bottom: 0.5rem;
  }

  .sidebar-link,
  .sidebar-expanded .sidebar-link {
    min-height: 0;
    max-height: 2.65rem;
    padding-block: 0.15rem;
    align-self: stretch;
  }

  .nav-icon {
    width: clamp(1.4rem, 3.5dvh, 2rem);
    height: clamp(1.4rem, 3.5dvh, 2rem);
    flex-basis: clamp(1.4rem, 3.5dvh, 2rem);
    max-height: 100%;
  }

  .nav-icon svg {
    width: 1.15rem;
    height: 1.15rem;
    max-height: 100%;
  }

  .sidebar-bottom {
    flex-shrink: 0;
    gap: 0.2rem;
    margin-top: 0;
    padding-top: 0.5rem;
    border-top: 1px solid rgb(255 255 255 / 18%);
  }

  .sidebar-action,
  .sidebar-expanded .sidebar-action {
    min-height: 2.25rem;
    padding-block: 0.2rem;
  }
}
</style>
<style>
/* Shared sizing for every page */
*,
*::before,
*::after {
  box-sizing: border-box;
}

html,
body {
  margin: 0;
  padding: 0;
}

body {
  font-family:
    system-ui,
    -apple-system,
    BlinkMacSystemFont,
    "Segoe UI",
    sans-serif;
  font-size: 16px;
  line-height: 1.5;
}

button,
input,
select,
textarea {
  font: inherit;
}

#app {
  min-height: 100dvh;
  width: 100%;
}
</style>

<style>
.page-enter-active {
  transition:
    opacity 0.45s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}

.page-leave-active {
  position: absolute;
  z-index: 1;
  inset: 0;
  width: 100%;
  pointer-events: none;
  transition:
    opacity 0.3s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.3s cubic-bezier(0.22, 1, 0.36, 1);
}

.page-enter-from {
  opacity: 0;
  transform: translateY(26px) scale(0.99);
}

.page-leave-to {
  opacity: 0;
  transform: translateY(-10px) scale(0.995);
}

.quiz-button,
.quiz-link,
.recommendation-card a,
.chat-form button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 0.45rem 1rem rgb(29 78 216 / 12%);
  transition:
    transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
    box-shadow 0.22s ease,
    background-color 0.22s ease,
    color 0.22s ease;
}

.quiz-button:hover:not(:disabled),
.quiz-link:hover:not(:disabled),
.recommendation-card a:hover,
.chat-form button:hover:not(:disabled) {
  transform: translateY(-3px);
  box-shadow: 0 0.85rem 1.5rem rgb(29 78 216 / 22%);
}

.quiz-button:active:not(:disabled),
.quiz-link:active:not(:disabled),
.recommendation-card a:active,
.chat-form button:active:not(:disabled) {
  transform: translateY(1px) scale(0.97);
  box-shadow: 0 0.3rem 0.65rem rgb(29 78 216 / 14%);
}

@media (prefers-reduced-motion: reduce) {
  .quiz-button,
  .quiz-link,
  .recommendation-card a,
  .chat-form button {
    transition: none;
  }
}
/* Sidebar appearance and alignment */

.app-sidebar {
  background: linear-gradient(165deg, #1428bd, #142aa8);
}

.dark-theme .app-sidebar {
  background: linear-gradient(165deg, #0b1b63, #071442);
}

.brand {
  flex-shrink: 0;
}

.nav-icon,
.sidebar-action-icon {
  width: 2rem;
  height: 2rem;
  flex: 0 0 2rem;
  border: 1px solid rgb(255 255 255 / 10%);
  border-radius: 0.65rem;
  background: rgb(255 255 255 / 9%);
  color: #facc15;
}

.nav-icon svg,
.sidebar-action-icon svg {
  display: block;
  width: 1.25rem;
  height: 1.25rem;
}

.sidebar-link {
  position: relative;
}

.sidebar-link.router-link-active::before {
  content: "";
  position: absolute;
  top: 0.5rem;
  bottom: 0.5rem;
  left: 0.2rem;
  width: 0.22rem;
  border-radius: 99px;
  background: #facc15;
}

.sidebar-link.router-link-active .nav-icon {
  border-color: #dbe5ff;
  background: #eaf0ff;
  color: #1d4ed8;
}

.sidebar-link:focus-visible,
.sidebar-action:focus-visible,
.brand:focus-visible {
  outline: 2px solid #facc15;
  outline-offset: 2px;
}

.sidebar-bottom {
  flex-shrink: 0;
}

@media (min-width: 781px) {
  .app-sidebar {
    padding: 1rem 0.75rem 0.75rem;
    scrollbar-width: thin;
  }

  .brand,
  .sidebar-expanded .brand {
    min-height: 4rem;
    padding: 0.2rem 0 1.25rem;
    margin-bottom: 1rem;
    border-bottom: 1px solid rgb(255 255 255 / 20%);
  }

  .sidebar-expanded .brand {
    gap: 0.65rem;
    padding-inline: 0.35rem;
  }

  .brand-icon {
    width: 2.6rem;
    height: 2.6rem;
    flex-basis: 2.6rem;
    border-radius: 0.85rem;
  }

  .app-label {
    font-size: 0.56rem;
    letter-spacing: 0.065em;
  }

  .brand strong {
    font-size: 1rem;
    line-height: 1.4;
  }

  .sidebar-nav {
    flex-shrink: 0;
    gap: 0.25rem;
    padding-bottom: 0.85rem;
  }

  .sidebar-link,
  .sidebar-action {
    min-height: 2.65rem;
    padding: 0.3rem 0.45rem;
    font-size: 0.78rem;
    line-height: 1.3;
  }

  .sidebar-expanded .sidebar-link,
  .sidebar-expanded .sidebar-action {
    gap: 0.65rem;
    padding-inline: 0.7rem;
  }

  .sidebar-bottom {
    gap: 0.25rem;
    padding-top: 0.65rem;
  }

  .user-summary,
  .sidebar-expanded .user-summary {
    min-height: 3.5rem;
    padding-block: 0.65rem;
  }

  .sidebar-expanded .user-summary {
    padding-inline: 0.7rem;
    gap: 0.65rem;
  }

  .user-avatar {
    width: 2rem;
    height: 2rem;
    flex-basis: 2rem;
  }

  .user-summary strong {
    font-size: 0.8rem;
  }

  .user-summary small {
    font-size: 0.58rem;
  }
}

/* Compact spacing for shorter displays */

@media (min-width: 781px) and (max-height: 800px) {
  .app-sidebar {
    padding-top: 0.75rem;
  }

  .brand,
  .sidebar-expanded .brand {
    padding-bottom: 0.85rem;
    margin-bottom: 0.75rem;
  }

  .sidebar-nav {
    gap: 0.15rem;
    padding-bottom: 0.5rem;
  }

  .sidebar-link,
  .sidebar-action {
    min-height: 2.3rem;
    padding-block: 0.2rem;
  }

  .nav-icon,
  .sidebar-action-icon {
    width: 1.8rem;
    height: 1.8rem;
    flex-basis: 1.8rem;
  }

  .sidebar-bottom {
    gap: 0.15rem;
    padding-top: 0.35rem;
  }

  .user-summary,
  .sidebar-expanded .user-summary {
    min-height: 3rem;
    padding-block: 0.4rem;
  }
}
@media (min-width: 781px) {
  .app-sidebar.teacher-sidebar {
    background: linear-gradient(160deg, #0b1548, #152eac);
  }

  .teacher-sidebar .sidebar-nav {
    flex: 0 1 auto;
    grid-auto-rows: auto;
    align-content: start;
    gap: 0.35rem;
    overflow-x: hidden;
    overflow-y: auto;
  }
  .teacher-sidebar .sidebar-bottom {
    margin-top: auto;
  }

  .teacher-sidebar .sidebar-link.router-link-active {
    background: #e1edff;
    color: #172554;
  }
}
@media (min-width: 1024px) {
  .has-sidebar .app-content.pricing-content {
    padding-block: 0.65rem;
  }

  .pricing-content .app-topbar {
    margin-bottom: 0.35rem;
  }
}
</style>

<script setup>
import StudentLearningAssignments from "../components/StudentLearningAssignments.vue";

defineProps({
  assignmentId: {
    type: String,
    default: "",
  },
});
</script>

<template>
  <main class="learning-page" :class="{ 'learning-list-page': !assignmentId }">
    <header v-if="!assignmentId" class="written-hero">
      <div>
        <p class="hero-label">WRITTEN &amp; PRACTICAL</p>
        <h1>Written &amp; practical assignments</h1>
        <p class="hero-description">
          View your teacher’s assignments, submit text or code, and check your
          marks and feedback.
        </p>
      </div>

      <svg
        class="written-hero-art"
        width="176"
        height="160"
        viewBox="0 0 176 160"
        fill="none"
        aria-hidden="true"
      >
        <rect x="29" y="26" width="111" height="123" rx="16" fill="#1642b6" />
        <rect x="23" y="20" width="111" height="123" rx="16" fill="#8bb8ff" />
        <rect x="33" y="31" width="91" height="101" rx="9" fill="#f5f8ff" />

        <path
          d="M47 17v17m22-17v17m22-17v17m22-17v17"
          stroke="#facc15"
          stroke-width="8"
          stroke-linecap="round"
        />
        <path
          d="M48 55h58M48 76h58M48 97h36"
          stroke="#639aff"
          stroke-width="6"
          stroke-linecap="round"
        />

        <rect x="7" y="98" width="61" height="49" rx="12" fill="#2450db" />
        <path
          d="m26 113-9 9 9 9m23-18 9 9-9 9m-9-20-6 23"
          stroke="white"
          stroke-width="4"
          stroke-linecap="round"
          stroke-linejoin="round"
        />

        <path d="m111 119 31-64 16 8-31 64-21 12z" fill="#facc15" />
        <path d="m142 55 5-10a9 9 0 0 1 16 8l-5 10z" fill="#f4a6bf" />
        <path d="m111 119 16 8-21 12z" fill="#17306b" />
      </svg>
    </header>

    <StudentLearningAssignments
      :key="assignmentId || 'list'"
      :assignment-id="assignmentId"
    />
  </main>
</template>

<style scoped>
.learning-page {
  width: 100%;
  max-width: 90rem;
  margin: 0 auto;
  box-sizing: border-box;
  font-family: system-ui, sans-serif;
  color: var(--text-primary);
}

.written-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.5rem;
  padding: 1.25rem 1.5rem;
  border: 1px solid #1268ef;
  border-radius: 1.2rem;
  background: linear-gradient(110deg, #0646f5, #168cf7);
}

.written-hero > div {
  min-width: 0;
}

.hero-label {
  margin: 0 0 0.55rem;
  color: #facc15;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.written-hero h1 {
  margin: 0;
  color: #facc15;
  font-size: clamp(1.5rem, 2.5vw, 2rem);
  line-height: 1.25;
  overflow-wrap: anywhere;
}

.hero-description {
  margin: 0.65rem 0 0;
  color: #fff;
  font-size: 0.9rem;
  line-height: 1.6;
}

.written-hero-art {
  display: block;
  width: 11rem;
  height: 10rem;
  flex-shrink: 0;
}

.task-page-header h1 {
  margin-top: 0;
}

.task-page-header p {
  color: var(--text-secondary);
  line-height: 1.6;
}

@media (min-width: 1100px) {
  :global(.has-sidebar:has(.learning-list-page) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.learning-list-page) .app-topbar) {
    position: relative;
    flex-shrink: 0;
    margin-bottom: 0.65rem;
  }

  :global(.has-sidebar:has(.learning-list-page) .page-transition-wrapper) {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .learning-list-page {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
    gap: 1rem;
  }

  .written-hero {
    flex-shrink: 0;
  }

  .learning-list-page > :deep(.learning-tasks) {
    flex: 1;
    min-height: 0;
  }
}

@media (min-width: 1100px) and (max-height: 780px) {
  .written-hero {
    padding: 0.85rem 1rem;
  }

  .written-hero-art {
    width: 8rem;
    height: 7rem;
  }
}

@media (max-width: 640px) {
  .written-hero {
    padding: 1rem;
  }

  .written-hero-art {
    display: none;
  }
}
.learning-page.learning-list-page {
  --assignment-shell-offset: 6rem;

  box-sizing: border-box;
  height: calc(100dvh - var(--assignment-shell-offset));
  min-height: 0;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  gap: 1rem;
}
</style>

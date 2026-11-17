<script setup>
import StudentClasses from "../components/StudentClasses.vue";
</script>

<template>
  <section class="classes-page">
    <header class="page-header">
      <div class="hero-copy">
        <p class="eyebrow">YOUR CLASSROOMS</p>
        <h1>My classes</h1>
        <p class="intro">
          Teacher-er class code diye join koro ar tomar joined classes ekhane
          manage koro.
        </p>
      </div>

      <svg
        class="hero-art"
        viewBox="0 0 240 190"
        fill="none"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="class-book-blue" x2="1" y2="1">
            <stop stop-color="#82b8ff" />
            <stop offset="1" stop-color="#1644c4" />
          </linearGradient>
        </defs>

        <ellipse
          cx="120"
          cy="170"
          rx="91"
          ry="13"
          fill="#063cb0"
          opacity=".3"
        />

        <path d="m35 132 114-19 62 27-114 23z" fill="#ffe36a" />
        <path d="M35 132v22l62 24v-15z" fill="#facc15" />
        <path d="m97 163 114-23v17L97 178z" fill="#dba200" />

        <path d="m44 117 111-18 48 21-108 23z" fill="#f5f8ff" />
        <path d="m95 143 108-23v14L95 157z" fill="#dbeafe" />

        <path d="m34 98 114-19 64 27-115 24z" fill="#79b0ff" />
        <path d="M34 98v22l63 25v-15z" fill="url(#class-book-blue)" />
        <path d="m97 130 115-24v17L97 145z" fill="#1642b6" />
        <path d="m139 141 16-4v37l-8-7-8 11z" fill="#facc15" />

        <path d="M74 56v35c26 22 69 23 94 2V56z" fill="#254ed5" />
        <path
          d="m28 49 92-30 96 31-95 34z"
          fill="#6494ff"
          stroke="#a4c6ff"
          stroke-width="2"
        />
        <path
          d="m120 48 53 20v39"
          stroke="#facc15"
          stroke-width="6"
          stroke-linecap="round"
        />
        <ellipse cx="120" cy="48" rx="8" ry="5" fill="#ffe477" />
        <path d="m173 101-7 21h15z" fill="#facc15" />
        <path
          d="m208 22 7-12m5 30 13-3"
          stroke="#facc15"
          stroke-width="5"
          stroke-linecap="round"
        />
      </svg>
    </header>

    <StudentClasses />
  </section>
</template>

<style scoped>
.classes-page {
  display: grid;
  gap: 1.25rem;
  min-width: 0;
  font-family: system-ui, sans-serif;
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.5rem;
  min-width: 0;
  padding: 1.4rem 1.75rem;
  border: 1px solid #1268ef;
  border-radius: 1.2rem;
  background: linear-gradient(110deg, #0646f5, #168cf7);
}

.hero-copy {
  min-width: 0;
}

.eyebrow {
  margin: 0 0 0.65rem;
  color: #facc15;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.1em;
}

h1 {
  margin: 0;
  color: #facc15;
  font-size: clamp(1.75rem, 4vw, 2.5rem);
  line-height: 1.2;
  overflow-wrap: anywhere;
}

.intro {
  max-width: 48rem;
  margin: 0.85rem 0 0;
  color: #fff;
  font-size: 0.9rem;
  line-height: 1.7;
}

.hero-art {
  width: clamp(8rem, 14vw, 13rem);
  height: auto;
  flex-shrink: 0;
}

@media (min-width: 1100px) {
  :global(.has-sidebar:has(.classes-page) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.classes-page) .app-topbar) {
    position: relative;
    flex-shrink: 0;
    margin-bottom: 0.75rem;
  }

  :global(.has-sidebar:has(.classes-page) .page-transition-wrapper) {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .classes-page {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .page-header {
    flex-shrink: 0;
  }

  .classes-page > :deep(.student-classes) {
    flex: 1;
    min-height: 0;
  }
}

@media (min-width: 1100px) and (max-height: 780px) {
  .page-header {
    padding: 0.9rem 1.25rem;
  }

  .hero-art {
    width: 8rem;
  }

  h1 {
    font-size: 2rem;
  }

  .intro {
    margin-top: 0.55rem;
  }
}

@media (max-width: 620px) {
  .page-header {
    padding: 1.25rem;
  }

  .hero-art {
    display: none;
  }
}
</style>

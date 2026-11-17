<script setup>
import StudentFeedback from "../components/StudentFeedback.vue";
</script>

<template>
  <section class="feedback-page">
    <header class="feedback-hero">
      <div class="hero-copy">
        <p class="eyebrow">YOUR LEARNING SUPPORT</p>
        <h1>Teacher feedback</h1>
        <p class="intro">
          Tomar teacher-er advice dekho, feedback onujayi practice kore learning
          improve koro.
        </p>
      </div>

      <svg
        class="feedback-art"
        width="180"
        height="140"
        viewBox="0 0 180 140"
        fill="none"
        aria-hidden="true"
      >
        <ellipse cx="96" cy="128" rx="67" ry="8" fill="#0641C4" opacity=".25" />
        <path
          d="M79 49h65a17 17 0 0 1 17 17v29a17 17 0 0 1-17 17h-7l-3 17-20-17H79a17 17 0 0 1-17-17V66a17 17 0 0 1 17-17Z"
          fill="#194BD6"
        />
        <path
          d="M74 43h65a17 17 0 0 1 17 17v29a17 17 0 0 1-17 17h-7l-3 17-20-17H74a17 17 0 0 1-17-17V60a17 17 0 0 1 17-17Z"
          fill="#4285FF"
        />
        <circle cx="93" cy="76" r="4" fill="#FFFFFF" />
        <circle cx="110" cy="76" r="4" fill="#FFFFFF" />
        <circle cx="127" cy="76" r="4" fill="#FFFFFF" />
        <path
          d="M34 20h59a17 17 0 0 1 17 17v28a17 17 0 0 1-17 17H60L39 99l-1-17h-4a17 17 0 0 1-17-17V37a17 17 0 0 1 17-17Z"
          fill="#D6E6FF"
        />
        <path
          d="M30 15h59a17 17 0 0 1 17 17v28a17 17 0 0 1-17 17H56L35 94l-1-17h-4a17 17 0 0 1-17-17V32a17 17 0 0 1 17-17Z"
          fill="#FFFFFF"
        />
        <path
          d="m60 29 6 12 14 2-10 10 2 14-12-7-12 7 2-14-10-10 14-2 6-12Z"
          fill="#FACC15"
        />
        <path d="m116 119 35-40 10 9-35 40-15 5 5-14Z" fill="#FACC15" />
        <path d="m151 79 5-6a6 6 0 0 1 9 8l-4 7" fill="#FDA4AF" />
        <path d="m111 133 5-14 10 9-15 5Z" fill="#172554" />
        <path
          d="m20 10-4-6m-7 18-7-2"
          stroke="#FACC15"
          stroke-width="4"
          stroke-linecap="round"
        />
      </svg>
    </header>

    <StudentFeedback />
  </section>
</template>

<style scoped>
.feedback-page {
  display: grid;
  gap: 1rem;
  width: 100%;
  max-width: 90rem;
  min-width: 0;
  margin-inline: auto;
  color: var(--text-primary);
  font-family: system-ui, sans-serif;
}

.feedback-hero {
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
  font-size: clamp(1.75rem, 3vw, 2.5rem);
  line-height: 1.2;
  overflow-wrap: anywhere;
}

.intro {
  max-width: 48rem;
  margin: 0.85rem 0 0;
  color: #fff;
  font-size: 0.95rem;
  line-height: 1.7;
}

.feedback-art {
  display: block;
  width: 11.25rem;
  height: 8.75rem;
  flex: 0 0 auto;
}

@media (min-width: 1100px) {
  :global(.has-sidebar:has(.feedback-page) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.feedback-page) .app-topbar) {
    position: relative;
    flex-shrink: 0;
    margin-bottom: 0.65rem;
  }

  :global(.has-sidebar:has(.feedback-page) .page-transition-wrapper) {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .feedback-page {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .feedback-hero {
    flex-shrink: 0;
  }
}

@media (min-width: 1100px) and (max-height: 780px) {
  .feedback-hero {
    padding: 0.85rem 1.25rem;
  }

  .feedback-art {
    width: 8rem;
    height: 6rem;
  }
}

@media (max-width: 600px) {
  .feedback-hero {
    padding: 1.25rem;
  }

  .feedback-art {
    display: none;
  }
}
</style>

<script setup>
defineProps({
  name: {
    type: String,
    required: true,
  },
});

const paths = {
  pricing:
    "M3 7h16a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Zm0 0V6a2 2 0 0 1 2-2h12v3m4 4h-5a2 2 0 0 0 0 4h5m-5-2h.01",
  dashboard: "M3 10 12 3l9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1V10Z",
  tutor:
    "M21 11a8 8 0 0 1-8 8H8l-5 3 1-6a8 8 0 1 1 17-5ZM12 6l1.2 2.8L16 10l-2.8 1.2L12 14l-1.2-2.8L8 10l2.8-1.2L12 6Z",
  practice:
    "M9.1 9a3 3 0 1 1 5.4 1.8C13.5 11.6 12 12 12 14m0 3h.01M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0Z",
  classes:
    "m3 5 9-3 9 3-9 3-9-3Zm0 0v5l9 3 9-3V5M3 10v5l9 3 9-3v-5M3 15v5l9 3 9-3v-5",
  quizzes:
    "M9 4H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-3M9 2h6v5H9V2Zm-1 12 3 3 5-6",
  written:
    "M13 3H5a2 2 0 0 0-2 2v15a2 2 0 0 0 2 2h10M7 7h6M7 11h4m2 9 7-7-3-3-7 7-1 4 4-1Zm4-10 2-2 3 3-2 2",
  results:
    "M14 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v6M7 7h8M7 11h5m3 7-1 5 4-2 4 2-1-5m1-4a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z",
  progress: "M4 20v-6m5 6V9m5 11V5m5 15V2",
  feedback:
    "M21 14a3 3 0 0 1-3 3h-7l-5 5v-5H5a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3h13a3 3 0 0 1 3 3v8ZM7 10l3 3 6-6",
  parents:
    "M16 21v-3a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v3m20 0v-3a4 4 0 0 0-4-4M13 6a4 4 0 1 1-8 0 4 4 0 0 1 8 0Zm4-4a4 4 0 0 1 0 8",
  calendar:
    "M8 2v4m8-4v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm2 10h2m4 0h2m-8 4h2m4 0h2",
  messages:
    "M15 13H9l-5 4v-4a3 3 0 0 1-2-3V6a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v4a3 3 0 0 1-3 3Zm-5 4a3 3 0 0 0 3 3h3l5 3v-4a3 3 0 0 0 1-2v-5a3 3 0 0 0-1-2",
  moon: "M21 13a9 9 0 1 1-10-10 7 7 0 0 0 10 10Z",
  sun: "M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z",
  logout: "M9 4H4v16h5m6-13 5 5-5 5M8 12h12",
  login: "M15 4h5v16h-5M9 7l5 5-5 5M3 12h11",
  register: "M12 5v14M5 12h14",
};
</script>

<template>
  <svg
    width="22"
    height="22"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.7"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    <path :d="paths[name] || paths.messages" />
  </svg>
</template>

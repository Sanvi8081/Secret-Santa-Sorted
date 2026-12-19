// Demo data is intentionally kept separate from UI code so it can be replaced
// by FastAPI service calls without changing the page components.
export const apiConfig = { baseUrl: import.meta.env.VITE_API_BASE_URL || '' }

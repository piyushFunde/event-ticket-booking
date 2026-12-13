export function apiUrl(path) {
  return (import.meta.env.VITE_API_ORIGIN || "") + "/api" + path;
}

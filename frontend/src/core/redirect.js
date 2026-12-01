// Адрес возврата после входа (?redirect=...). Пропускаем только внутренние пути
// вида "/invite/abc", чтобы по чужой ссылке нельзя было увести человека на другой сайт.
export function safeRedirect(value, fallback = '/') {
  const ok = typeof value === 'string' && value.startsWith('/') && !value.startsWith('//')
  return ok ? value : fallback
}

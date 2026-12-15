// Помощники для работы с неделями и датами (без библиотек).
const MONTHS = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']

export const DAY_NAMES = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

// Часы, на которые можно отметить доступность: слоты 08:00 … 20:00 (шаг 1 час)
export const HOURS = Array.from({ length: 13 }, (_, i) => 8 + i)

export const pad = (n) => String(n).padStart(2, '0')

// Date -> "2026-12-14"
export function toISODate(d) {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

// Понедельник той недели, в которую попадает дата
export function startOfWeek(d) {
  const x = new Date(d.getFullYear(), d.getMonth(), d.getDate())
  x.setDate(x.getDate() - ((x.getDay() + 6) % 7))
  return x
}

export function addDays(d, n) {
  const x = new Date(d)
  x.setDate(x.getDate() + n)
  return x
}

// "14–20 декабря 2026"
export function formatWeekRange(start) {
  const end = addDays(start, 6)
  const sm = start.getMonth()
  const em = end.getMonth()
  if (start.getFullYear() !== end.getFullYear()) {
    return `${start.getDate()} ${MONTHS[sm]} ${start.getFullYear()} – ${end.getDate()} ${MONTHS[em]} ${end.getFullYear()}`
  }
  if (sm === em) return `${start.getDate()}–${end.getDate()} ${MONTHS[sm]} ${end.getFullYear()}`
  return `${start.getDate()} ${MONTHS[sm]} – ${end.getDate()} ${MONTHS[em]} ${end.getFullYear()}`
}

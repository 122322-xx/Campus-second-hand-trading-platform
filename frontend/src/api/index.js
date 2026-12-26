import http from './http'

export const authApi = {
  login: (payload) => http.post('auth/login', payload),
  register: (payload) => http.post('auth/register', payload),
  me: () => http.get('auth/me'),
  logout: () => http.post('auth/logout'),
  updateProfile: (payload) => http.patch('auth/me', payload),
}

export const catalogApi = {
  categories: () => http.get('categories'),
  courses: (params = {}) => http.get('courses', { params }),
  books: (params = {}) => http.get('books', { params }),
  book: (id) => http.get(`books/${id}`),
}

export const listingApi = {
  list: (params = {}) => http.get('listings', { params }),
  detail: (id) => http.get(`listings/${id}`),
  create: (payload) => http.post('listings', payload),
  update: (id, payload) => http.patch(`listings/${id}`, payload),
  mine: (params = {}) => http.get('me/listings', { params }),
  addFavorite: (id) => http.put(`favorites/${id}`),
  removeFavorite: (id) => http.delete(`favorites/${id}`),
  favorites: (params = {}) => http.get('favorites', { params }),
}

export const orderApi = {
  create: (listingId, idempotencyKey) =>
    http.post('orders', { listing_id: listingId }, { headers: { 'Idempotency-Key': idempotencyKey } }),
  list: (params = {}) => http.get('orders', { params }),
  detail: (id) => http.get(`orders/${id}`),
  transition: (id, action) => http.post(`orders/${id}/status`, { action }),
  review: (id, payload) => http.post(`orders/${id}/review`, payload),
}

export const statsApi = {
  coursePrices: (params = {}) => http.get('stats/course-prices', { params }),
  cheapest: (params = {}) => http.get('stats/cheapest', { params }),
  overview: () => http.get('stats/overview'),
}

export const adminApi = {
  acceptance: () => http.get('admin/acceptance'),
  events: (params = {}) => http.get('admin/events', { params }),
  audit: (params = {}) => http.get('admin/audit', { params }),
  expire: () => http.post('admin/expire'),
  triggerBackup: (mode = 'MYSQLDUMP') =>
    http.post('admin/backup', { mode }, { timeout: 240000 }),
  restoreBackup: (backupId = null) =>
    http.post(
      'admin/backup/restore',
      backupId ? { backup_id: backupId } : {},
      { timeout: 240000 },
    ),
  importCsv: (resource, file) => {
    const form = new FormData()
    form.append('file', file)
    return http.post(`admin/import/${resource}`, form)
  },
}

export const aiApi = {
  priceAdvice: (listingId) => http.post('ai/price-advice', { listing_id: listingId }, { timeout: 60000 }),
}

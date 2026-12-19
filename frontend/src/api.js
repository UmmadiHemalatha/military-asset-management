import axios from 'axios'

const api = axios.create({
  baseURL: '/api/',
  headers: {
    'Content-Type': 'application/json',
  },
})

api.interceptors.request.use((config) => {
  const auth = sessionStorage.getItem('auth')

  if (auth) {
    config.headers.Authorization = `Basic ${auth}`
  }

  return config
})

export default api
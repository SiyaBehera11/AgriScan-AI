import axios from 'axios'

export const api = axios.create({ baseURL: '/api', timeout: 5000 })
export type HealthResponse = { status: string; service: string; model_available: boolean; model_status: string }
export const getHealth = () => api.get<HealthResponse>('/health')

export type TopPrediction = { class_name: string; class_key?: string | null; probability: number }
export type PredictionResponse = {
  diagnosis_id: number
  plant_species: string
  predicted_disease: string
  health_status: 'Healthy' | 'Diseased' | 'Inconclusive'
  confidence: number
  top_predictions: TopPrediction[]
  model_version: string
  created_at: string
}

export const predictImage = (file: File) => {
  const form = new FormData()
  form.append('file', file)
  return api.post<PredictionResponse>('/predict', form, { timeout: 120_000 })
}

export type DiagnosisRecord = {
  id: number
  image_url: string
  original_filename: string
  plant_species: string
  predicted_disease: string
  health_status: 'Healthy' | 'Diseased' | 'Inconclusive'
  confidence: number
  top_predictions: TopPrediction[]
  model_version: string
  created_at: string
}
export type PageResponse<T> = { items: T[]; total: number; page: number; page_size: number; pages: number }
export type HistoryFilters = { search?: string; health_status?: string; date_from?: string; date_to?: string; sort?: string; page?: number; page_size?: number }
export const getHistory = (params: HistoryFilters) => api.get<PageResponse<DiagnosisRecord>>('/history', { params })
export const getHistoryRecord = (id: number) => api.get<DiagnosisRecord>(`/history/${id}`)
export const deleteHistoryRecord = (id: number) => api.delete<{ deleted_count: number }>(`/history/${id}`)
export const clearHistory = () => api.delete<{ deleted_count: number }>('/history')

export type CountItem = { name: string; count: number }
export type DashboardStats = {
  total_analyses: number
  healthy_count: number
  diseased_count: number
  inconclusive_count: number
  most_frequent_disease: CountItem | null
  health_distribution: CountItem[]
  disease_frequency: CountItem[]
  plant_distribution: CountItem[]
  diagnosis_activity: { date: string; count: number }[]
  recent_diagnoses: DiagnosisRecord[]
}
export const getDashboardStats = () => api.get<DashboardStats>('/dashboard/stats')

export type AnalyticsData = {
  total_analyses: number
  health_distribution: CountItem[]
  healthy_to_diseased_ratio: number | null
  disease_frequency: CountItem[]
  plant_distribution: CountItem[]
  plant_disease_distribution: { plant_species: string; disease: string; count: number }[]
  weekly_trend: { week_start: string; count: number }[]
  monthly_trend: { month: string; count: number }[]
}
export const getAnalytics = () => api.get<AnalyticsData>('/analytics')

export type DiseaseEntry = {
  id: number
  class_name: string
  disease_name: string
  plant_species: string
  category: string
  description: string
  symptoms: string
  causes: string
  prevention: string
  management: string
  reference_url: string
}
export type DiseasePage = PageResponse<DiseaseEntry> & { plants: string[] }
export const getDiseases = (params: { search?: string; plant?: string; category?: string; page?: number; page_size?: number }) => api.get<DiseasePage>('/diseases', { params })
export const getDisease = (id: number) => api.get<DiseaseEntry>(`/diseases/${id}`)
export const downloadReport = (id: number) => api.get<Blob>(`/report/${id}`, { responseType: 'blob', timeout: 30_000 })
export const downloadHistoryCsv = (params: HistoryFilters) => api.get<Blob>('/export/csv', { params, responseType: 'blob', timeout: 30_000 })

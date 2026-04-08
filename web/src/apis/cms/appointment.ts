import request from '@/utils/http'

export interface AppointmentItem {
  id: string
  name: string
  phone: string
  contactTime: string
  status: number
  gender?: number | null
  productId?: string | null
  description?: string | null
  [key: string]: unknown
}

export interface AppointmentPageResult {
  list: AppointmentItem[]
  total: number
}

export async function listAppointment(params: {
  name?: string
  phone?: string
  status?: number | null
  page: number
  size: number
}) {
  const res = await request.get<AppointmentPageResult>({
    url: '/api/cms/appointment/page',
    params: {
      name: params.name,
      phone: params.phone,
      status: params.status ?? undefined,
      page: params.page,
      page_size: params.size
    }
  })
  return res.data
}

export function updateAppointmentStatus(id: string, status: number) {
  return request.request<null>({
    url: `/api/cms/appointment/${id}/status`,
    method: 'PATCH',
    data: { status }
  })
}

export function deleteAppointment(id: string) {
  return request.delete<null>({
    url: `/api/cms/appointment/${id}`
  })
}

// Backend sağlık uç noktası. Tipler şimdilik elle yazıldı; ileride OpenAPI şemasından üretilecek.

export interface HazirlikYaniti {
  durum: 'hazir' | 'hazir_degil'
  veritabani: boolean
  postgis_surumu: string | null
}

const API_ADRESI: string = import.meta.env.VITE_API_ADRESI ?? 'http://localhost:8000'

export async function hazirlikDurumunuGetir(sinyal?: AbortSignal): Promise<HazirlikYaniti> {
  const yanit = await fetch(`${API_ADRESI}/api/v1/saglik/hazir`, { signal: sinyal })
  // 503 de geçerli bir gövde döner (veritabani: false); yalnızca beklenmeyen kodlarda hata
  if (!yanit.ok && yanit.status !== 503) {
    throw new Error(`Beklenmeyen yanıt: HTTP ${yanit.status}`)
  }
  return (await yanit.json()) as HazirlikYaniti
}

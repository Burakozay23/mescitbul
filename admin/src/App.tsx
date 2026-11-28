import { useEffect, useState } from 'react'
import { AppShell, Badge, Card, Group, Loader, Stack, Text, Title } from '@mantine/core'
import { hazirlikDurumunuGetir, type HazirlikYaniti } from './api/saglik'

type Durum =
  | { tur: 'yukleniyor' }
  | { tur: 'hata'; mesaj: string }
  | { tur: 'tamam'; veri: HazirlikYaniti }

function SunucuDurumu() {
  const [durum, setDurum] = useState<Durum>({ tur: 'yukleniyor' })

  useEffect(() => {
    const iptal = new AbortController()
    hazirlikDurumunuGetir(iptal.signal)
      .then((veri) => setDurum({ tur: 'tamam', veri }))
      .catch((hata: unknown) => {
        if (iptal.signal.aborted) return
        setDurum({
          tur: 'hata',
          mesaj: hata instanceof Error ? hata.message : 'Sunucuya ulaşılamadı',
        })
      })
    return () => iptal.abort()
  }, [])

  if (durum.tur === 'yukleniyor') {
    return (
      <Group gap="xs">
        <Loader size="xs" />
        <Text size="sm">Sunucu kontrol ediliyor…</Text>
      </Group>
    )
  }
  if (durum.tur === 'hata') {
    return (
      <Stack gap={4}>
        <Badge color="red">Sunucuya ulaşılamadı</Badge>
        <Text size="sm" c="dimmed">
          {durum.mesaj}. Backend çalışıyor mu? (uvicorn app.main:uygulama)
        </Text>
      </Stack>
    )
  }
  const { veri } = durum
  return (
    <Group gap="xs">
      <Badge color={veri.durum === 'hazir' ? 'green' : 'red'}>
        {veri.durum === 'hazir' ? 'Sunucu hazır' : 'Sunucu hazır değil'}
      </Badge>
      {veri.postgis_surumu && (
        <Text size="sm" c="dimmed">
          PostGIS {veri.postgis_surumu}
        </Text>
      )}
    </Group>
  )
}

export default function App() {
  return (
    <AppShell header={{ height: 56 }} padding="lg">
      <AppShell.Header>
        <Group h="100%" px="lg">
          <Title order={4}>MescitBul Yönetim</Title>
        </Group>
      </AppShell.Header>
      <AppShell.Main>
        <Card withBorder maw={560}>
          <Stack gap="sm">
            <Title order={5}>Altyapı durumu</Title>
            <SunucuDurumu />
            <Text size="sm" c="dimmed">
              Moderasyon ekranları ve giriş Phase 6'da eklenecek.
            </Text>
          </Stack>
        </Card>
      </AppShell.Main>
    </AppShell>
  )
}

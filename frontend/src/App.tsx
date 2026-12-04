import { Button as AdminButton, Form, Input } from 'antd'
import { useTranslation } from 'react-i18next'
import { Link, Navigate, Route, Routes } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { HealthStatus } from './HealthStatus'

function Practice() {
  const { t } = useTranslation()

  return (
    <main>
      <h1>{t('practice')}</h1>
      <p>{t('practicePlaceholder')}</p>
      <HealthStatus />
      <Button asChild>
        <Link to="/admin">{t('management')}</Link>
      </Button>
    </main>
  )
}

function Admin() {
  const { t } = useTranslation()

  return (
    <main>
      <h1>{t('management')}</h1>
      <p>{t('managementPlaceholder')}</p>
      <HealthStatus />
      <Form layout="vertical">
        <Form.Item label={t('exampleField')}>
          <Input disabled placeholder={t('unavailable')} />
        </Form.Item>
        <AdminButton type="primary" disabled>{t('unavailable')}</AdminButton>
      </Form>
      <Link to="/practice">{t('practice')}</Link>
    </main>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/practice" replace />} />
      <Route path="/practice" element={<Practice />} />
      <Route path="/admin" element={<Admin />} />
    </Routes>
  )
}

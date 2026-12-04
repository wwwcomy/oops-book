import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

void i18n.use(initReactI18next).init({
  lng: 'en',
  fallbackLng: 'en',
  interpolation: { escapeValue: false },
  resources: {
    en: {
      translation: {
        practice: 'Practice',
        practicePlaceholder: 'The practice area is coming soon.',
        management: 'Management',
        managementPlaceholder: 'The management area is coming soon.',
        exampleField: 'Example field',
        unavailable: 'Not available yet',
        healthLoading: 'Checking backend service...',
        healthAvailable: 'Backend service is available.',
        healthUnavailable: 'Backend service status could not be confirmed.',
      },
    },
  },
})

export default i18n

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
        login: 'Log in',
        register: 'Create account',
        email: 'Email',
        password: 'Password',
        passwordHint: 'Use 8 to 128 characters. Email addresses are not verified.',
        role: 'Role',
        student: 'Student',
        parent: 'Parent',
        invalidCredentials: 'Invalid email or password.',
        emailInUse: 'This email is already registered.',
        invalidRegistration: 'Check the email, password, and role.',
        authRequestFailed: 'The request could not be completed. Please try again.',
        checkingSession: 'Checking your session...',
        sessionError: 'Your session could not be checked. Please try again.',
        retry: 'Try again',
        logout: 'Log out',
        logoutError: 'Could not log out. Please try again.',
        needAccount: 'Create an account',
        alreadyHaveAccount: 'Already have an account? Log in',
      },
    },
  },
})

export default i18n

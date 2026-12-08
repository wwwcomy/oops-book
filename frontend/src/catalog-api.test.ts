import { expect, it } from 'vitest'
import { readCatalog, subjectCodes } from './catalog-api'
import i18n from './i18n'

const grades = Array.from({ length: 12 }, (_, index) => ({
  number: index + 1,
  subjects: [...subjectCodes],
}))

it('reads a valid catalog and provides English names for each subject', async () => {
  const catalog = await readCatalog(new Response(JSON.stringify({ grades })))
  expect(catalog.grades).toEqual(grades)
  expect(subjectCodes.map((code) => i18n.t(`subjectsByCode.${code}`))).toEqual([
    'Chinese Language', 'Mathematics', 'English', 'Physics',
    'Chemistry', 'Biology', 'History', 'Geography',
  ])
})

it.each([
  {},
  { grades: [] },
  { grades: grades.map((grade) => ({ ...grade, number: 1 })) },
  { grades: grades.map((grade) => ({ ...grade, subjects: [] })) },
  { grades: grades.map((grade) => ({ ...grade, subjects: ['unknown'] })) },
  { grades: grades.map((grade) => ({ ...grade, subjects: ['math', 'math'] })) },
])('rejects malformed catalog data', async (body) => {
  await expect(readCatalog(new Response(JSON.stringify(body)))).rejects.toThrow()
})

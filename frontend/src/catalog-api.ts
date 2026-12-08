export const subjectCodes = [
  'chinese', 'math', 'english', 'physics', 'chemistry', 'biology', 'history', 'geography',
] as const

export type SubjectCode = (typeof subjectCodes)[number]
export type Grade = { number: number; subjects: SubjectCode[] }
export type Catalog = { grades: Grade[] }

function isSubjectCode(value: unknown): value is SubjectCode {
  return typeof value === 'string' && subjectCodes.some((code) => code === value)
}

export async function readCatalog(response: Response): Promise<Catalog> {
  const body: unknown = await response.json()
  if (
    typeof body !== 'object' || body === null || !('grades' in body) ||
    !Array.isArray(body.grades) || body.grades.length !== 12
  ) {
    throw new Error('Invalid catalog response')
  }
  const grades = body.grades.map((grade: unknown, index: number): Grade => {
    if (
      typeof grade !== 'object' || grade === null ||
      !('number' in grade) || grade.number !== index + 1 ||
      !('subjects' in grade) || !Array.isArray(grade.subjects) ||
      grade.subjects.length === 0 || !grade.subjects.every(isSubjectCode) ||
      new Set(grade.subjects).size !== grade.subjects.length
    ) {
      throw new Error('Invalid catalog grade')
    }
    return { number: grade.number, subjects: grade.subjects }
  })
  return { grades }
}

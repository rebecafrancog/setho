/** Texto de um erro capturado num catch (que o TypeScript trata como unknown). */
export function errorMessage(error: unknown, fallback: string) {
  return error instanceof Error && error.message ? error.message : fallback;
}

export class ApiError extends Error {
  constructor(public status: number, public field?: string, message?: string) {
    super(message ?? `Request failed (${status})`);
  }
}

export async function put<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new ApiError(res.status, data.field, data.message);
  }
  return res.json();
}

export async function get<T>(path: string): Promise<T> {
  const res = await fetch(`/api${path}`);
  if (!res.ok) throw new ApiError(res.status);
  return res.json();
}

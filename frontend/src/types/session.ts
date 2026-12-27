export type Session = {
  user: { name: string; email: string } | null
  /** Ninguém se cadastrou ainda. */
  first_access: boolean
  code_required: boolean
}

export type LoginPayload = { email: string; password: string }

export type RegisterPayload = LoginPayload & { name: string; code: string }

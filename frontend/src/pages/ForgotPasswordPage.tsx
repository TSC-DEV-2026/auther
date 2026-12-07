import { FormEvent, useState } from "react"
import { Link } from "react-router-dom"

import { PublicFrame } from "@/components/PublicFrame"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { forgotPassword } from "@/services/auth.service"
import { toastSuccess } from "@/store/toast.store"

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("")

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    try {
      const result = await forgotPassword(email.trim())
      toastSuccess(result.message)
    } catch {
      // o interceptor já mostra o aviso
    }
  }

  return (
    <PublicFrame title="Esqueci a senha">
      <form className="space-y-4" onSubmit={onSubmit}>
        <div className="space-y-2">
          <Label htmlFor="email">E-mail</Label>
          <Input id="email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
        </div>
        <Button type="submit" className="w-full">Enviar</Button>
        <Link to="/login" className="block text-center text-sm text-muted-foreground">
          Voltar ao login
        </Link>
      </form>
    </PublicFrame>
  )
}

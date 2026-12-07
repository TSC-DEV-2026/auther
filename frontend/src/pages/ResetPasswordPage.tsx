import { FormEvent, useState } from "react"
import { Link, useNavigate, useSearchParams } from "react-router-dom"

import { PublicFrame } from "@/components/PublicFrame"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { resetPassword } from "@/services/auth.service"
import { toastError, toastSuccess } from "@/store/toast.store"

export function ResetPasswordPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const [token] = useState(() => params.get("token") || "")
  const [password, setPassword] = useState("")
  const [confirm, setConfirm] = useState("")

  if (token && window.location.search.includes("token=")) {
    window.history.replaceState({}, "", "/reset-password")
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (password !== confirm) {
      toastError("A confirmação não confere com a senha nova.")
      return
    }
    if (!token) {
      toastError("Token ausente. Abra o link enviado por e-mail.")
      return
    }
    try {
      await resetPassword(token, password)
      toastSuccess("Senha definida. Você já pode entrar.")
      navigate("/login", { replace: true })
    } catch {
      // o interceptor já mostra o aviso
    }
  }

  return (
    <PublicFrame title="Definir senha">
      <form className="space-y-4" onSubmit={onSubmit}>
        <div className="space-y-2">
          <Label htmlFor="password">Senha nova</Label>
          <Input id="password" type="password" autoComplete="new-password" minLength={8} maxLength={72} value={password} onChange={(event) => setPassword(event.target.value)} required />
        </div>
        <div className="space-y-2">
          <Label htmlFor="confirm">Confirmar senha</Label>
          <Input id="confirm" type="password" autoComplete="new-password" minLength={8} maxLength={72} value={confirm} onChange={(event) => setConfirm(event.target.value)} required />
        </div>
        <Button type="submit" className="w-full">Salvar</Button>
        <Link to="/login" className="block text-center text-sm text-muted-foreground">
          Ir para o login
        </Link>
      </form>
    </PublicFrame>
  )
}

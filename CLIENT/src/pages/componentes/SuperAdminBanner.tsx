import { useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";
import API_BASE_URL from "../../utils/api";
import { useState } from "react";

export default function SuperAdminBanner() {
  const { organizador, impersonating, login } = useAuth();
  const navigate = useNavigate();
  const [erro, setErro] = useState("");

  if (!impersonating || !organizador || organizador.is_superadmin) return null;

  const volver = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/organizador/admin/restaurar/`, { method: "POST" });
      if (!response.ok) throw new Error("Non se puido recuperar a sesión de superusuario.");
      login(await response.json());
      navigate("/superadmin");
    } catch {
      setErro("Non se puido recuperar a sesión de superusuario.");
    }
  };

  return (
    <div
      style={{
        position: "fixed", bottom: 16, right: 16, zIndex: 3000, background: "#212529", color: "#fff",
        padding: "10px 16px", borderRadius: 12, display: "flex", gap: 12, alignItems: "center",
        boxShadow: "0 4px 12px rgba(0,0,0,.3)",
      }}
    >
      <span>Vendo como <strong>{organizador.email}</strong></span>
      <button className="btn btn-sm btn-light" onClick={volver}>Volver a superusuario</button>
      {erro && <span role="alert">{erro}</span>}
    </div>
  );
}

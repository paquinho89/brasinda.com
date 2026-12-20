import { useState } from "react";
import { Button, Card, Container } from "react-bootstrap";
import { FaArrowLeft } from "react-icons/fa";
import { useNavigate, useOutletContext } from "react-router-dom";
import type { OutletContext } from "./0ElementoPadre";
import CamposPreguntas, { validarPreguntas } from "./CamposPreguntas";

export default function Preguntas() {
  const { evento, setEvento } = useOutletContext<OutletContext>();
  const navigate = useNavigate();
  const [error, setError] = useState("");

  const continuar = () => {
    const erro = validarPreguntas(evento);
    if (erro) {
      setError(erro);
      return;
    }
    navigate("/crear-evento/fecha");
  };

  return (
    <Container className="py-5 d-flex justify-content-center">
      <Card className="shadow-sm" style={{ maxWidth: "600px", width: "100%" }}>
        <Card.Body className="p-4">
          <h3 className="text-center mb-2">Queres preguntarlle algo ao asistente?</h3>
          <p className="text-muted text-center">Este paso é opcional (A pregunta será formulada no momento da reserva)</p>
          <CamposPreguntas evento={evento} setEvento={setEvento} onRemoveQuestion={() => setError("")} />
          {error && <div role="alert" className="alert alert-danger">{error}</div>}
          <div className="d-flex justify-content-between mt-4">
            <Button className="boton-avance" onClick={() => navigate("/crear-evento/cartel")}><FaArrowLeft className="me-2" />Volver</Button>
            <Button className="reserva-entrada-btn" onClick={continuar}>Continuar</Button>
          </div>
        </Card.Body>
      </Card>
    </Container>
  );
}

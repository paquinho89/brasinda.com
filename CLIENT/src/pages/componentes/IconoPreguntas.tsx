import { FaQuestion } from "react-icons/fa";

export default function IconoPreguntas() {
  return (
    <span aria-hidden="true" style={{ color: "#ff0093", marginRight: 8, fontSize: "1.2em", whiteSpace: "nowrap" }}>
      <FaQuestion style={{ transform: "rotate(180deg)" }} />
      <FaQuestion style={{ marginLeft: "-0.2em" }} />
    </span>
  );
}

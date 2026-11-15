import json
import tempfile
from datetime import timedelta
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import QueryDict
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from PyPDF2 import PdfReader
from PIL import Image

from .models import Evento, ReservaButaca
from .serializers import EventoSerializer


class PreguntasReservaTests(TestCase):
    def setUp(self):
        self.organizador = get_user_model().objects.create_user(
            username="organizador", email="organizador@example.com", password="test"
        )
        self.evento = Evento.objects.create(
            organizador=self.organizador,
            tipo_evento="Concerto",
            nome_evento="Evento",
            descripcion_evento="Descrición",
            data_evento=timezone.now() + timedelta(days=30),
            entradas_venta=20,
            tipo_gestion_entrada=Evento.TIPO_ENTRADA_PAGINA,
            prezo_recibe_organizador=Decimal("10"),
            prezo_venta=Decimal("10"),
            pregunta1="Que talla precisas?",
            resposta1=["XL", "L", "M", "S", "XS"],
            pregunta2="Que prefires?",
            resposta2=["A", "B"],
        )
        self.client = APIClient()

    def test_evento_serializer_multipart_and_invalid_options(self):
        data = QueryDict(mutable=True)
        data.update({
            "pregunta1": "Que talla precisas?",
            "resposta1": json.dumps(["XL", "L", "M", "S", "XS"]),
        })
        serializer = EventoSerializer(self.evento, data=data, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["resposta1"], ["XL", "L", "M", "S", "XS"])

        for invalid in (["XL", "XL"], ["XL", ""], "XL"):
            serializer = EventoSerializer(self.evento, data={"resposta1": invalid}, partial=True)
            self.assertFalse(serializer.is_valid())

        serializer = EventoSerializer(self.evento, data={"pregunta1": ""}, partial=True)
        self.assertFalse(serializer.is_valid())

    def test_evento_serializer_allows_question_without_options(self):
        data = QueryDict(mutable=True)
        data.update({"pregunta1": "Que precisas?", "resposta1": "[]"})
        serializer = EventoSerializer(self.evento, data=data, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["resposta1"], [])

    def test_edit_questions_with_and_without_image_preserves_previous_answers(self):
        anterior = ReservaButaca.objects.create(
            evento=self.evento, zona="sen-plano", estado=ReservaButaca.ESTADO_CONFIRMADO,
            pregunta1="Que talla precisas?", resposta1=["XL"],
        )
        self.client.force_authenticate(self.organizador)
        url = reverse("evento_detail", args=[self.evento.id])
        datos = {"pregunta1": "Novo texto?", "resposta1": [],
                 "pregunta2": "Nova elección?", "resposta2": ["Un", "Dous"]}
        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            for formato in ("json", "multipart"):
                with self.subTest(formato=formato):
                    payload = dict(datos)
                    if formato == "multipart":
                        image = BytesIO()
                        Image.new("RGB", (1, 1)).save(image, format="PNG")
                        payload["imaxe_evento"] = SimpleUploadedFile("cartel.png", image.getvalue(), content_type="image/png")
                        payload["resposta1"] = json.dumps(datos["resposta1"])
                        payload["resposta2"] = json.dumps(datos["resposta2"])
                    response = self.client.patch(url, payload, format=formato)
                    self.assertEqual(response.status_code, 200, response.data)
                    self.assertEqual(response.data["pregunta1"], "Novo texto?")
                    self.assertEqual(response.data["resposta1"], [])
                    self.assertEqual(response.data["resposta2"], ["Un", "Dous"])

            anterior.refresh_from_db()
            self.assertEqual(anterior.pregunta1, "Que talla precisas?")
            self.assertEqual(anterior.resposta1, ["XL"])
            self.client.force_authenticate(None)
            response = self.client.get(reverse("evento_detail_public", args=[self.evento.id]))
            self.assertEqual(response.data["pregunta2"], "Nova elección?")
            response = self.client.put(
                reverse("invitacions_sen_plano", args=[self.evento.id]),
                {"cantidade": 1, "resposta1": ["Texto libre"], "resposta2": ["Dous"]},
                format="json",
            )
            self.assertEqual(response.status_code, 200, response.data)
            nova = ReservaButaca.objects.exclude(id=anterior.id).get()
            self.assertEqual(nova.pregunta1, "Novo texto?")
            self.assertEqual(nova.resposta2, ["Dous"])

    def test_free_response_is_saved_for_both_reservation_flows(self):
        self.evento.resposta1 = []
        self.evento.save()
        for name, payload in (
            ("invitacions_sen_plano", {"cantidade": 2}),
            ("reservar_entradas", {"zona": "central", "entradas": [{"row": 1, "seat": 1}]}),
        ):
            payload.update({"resposta1": ["  Unha resposta libre  "], "resposta2": ["A", "B"]})
            response = self.client.generic(
                "PUT" if name == "invitacions_sen_plano" else "POST",
                reverse(name, args=[self.evento.id]),
                json.dumps(payload), content_type="application/json",
            )
            self.assertEqual(response.status_code, 200, response.data)

        reservas = ReservaButaca.objects.filter(evento=self.evento)
        self.assertEqual(reservas.count(), 3)
        for reserva in reservas:
            self.assertEqual(reserva.pregunta1, self.evento.pregunta1)
            self.assertEqual(reserva.resposta1, ["Unha resposta libre"])
            self.assertEqual(reserva.resposta2, ["A", "B"])

    def test_free_response_requires_one_nonblank_text(self):
        self.evento.resposta1 = []
        self.evento.save()
        url = reverse("invitacions_sen_plano", args=[self.evento.id])
        for resposta in ([], ["  "], ["a", "b"], "text"):
            response = self.client.put(
                url, {"cantidade": 1, "resposta1": resposta, "resposta2": ["A"]}, format="json"
            )
            self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(ReservaButaca.objects.exists())

    def test_sen_plano_saves_multiple_choices_for_all_tickets_and_lists_them(self):
        response = self.client.put(
            reverse("invitacions_sen_plano", args=[self.evento.id]),
            {"cantidade": 2, "email": "buyer@example.com", "nome_xeral": "Comprador",
             "resposta1": ["XL", "S"], "resposta2": ["B"]},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        reservas = list(ReservaButaca.objects.filter(evento=self.evento))
        self.assertEqual(len(reservas), 2)
        for reserva in reservas:
            self.assertEqual(reserva.pregunta1, "Que talla precisas?")
            self.assertEqual(reserva.resposta1, ["XL", "S"])
            self.assertEqual(reserva.resposta2, ["B"])
            self.assertEqual(reserva.estado, ReservaButaca.ESTADO_TEMPORAL)

        self.client.force_authenticate(self.organizador)
        response = self.client.get(reverse("listado_invitacions", args=[self.evento.id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["invitacions"][0]["resposta1"], ["XL", "S"])

    def test_con_plano_stores_answers_and_keeps_them_on_confirmation(self):
        payload = {
            "zona": "central", "entradas": [{"row": 1, "seat": 1}],
            "email": "buyer@example.com", "resposta1": ["M", "XS"], "resposta2": ["A"],
        }
        url = reverse("reservar_entradas", args=[self.evento.id])
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        reserva = ReservaButaca.objects.get(evento=self.evento)
        self.assertEqual(reserva.resposta1, ["M", "XS"])
        response = self.client.post(url, {**payload, "confirmada": True}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado, ReservaButaca.ESTADO_CONFIRMADO)
        self.assertEqual(reserva.resposta1, ["M", "XS"])

    def test_confirmation_keeps_original_answers_if_event_questions_change(self):
        url = reverse("reservar_entradas", args=[self.evento.id])
        payload = {
            "zona": "central", "entradas": [{"row": 1, "seat": 1}],
            "resposta1": ["M"], "resposta2": ["A"],
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.evento.pregunta1 = "Outra pregunta"
        self.evento.resposta1 = ["Outra opción"]
        self.evento.save()
        response = self.client.post(url, {**payload, "confirmada": True}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        reserva = ReservaButaca.objects.get(evento=self.evento)
        self.assertEqual(reserva.pregunta1, "Que talla precisas?")
        self.assertEqual(reserva.resposta1, ["M"])

    def test_public_reservation_rejects_missing_or_invalid_answers(self):
        for answers in (
            {},
            {"resposta1": ["XL"], "resposta2": []},
            {"resposta1": ["outra"], "resposta2": ["A"]},
            {"resposta1": ["XL", "XL"], "resposta2": ["A"]},
            {"resposta1": "XL", "resposta2": ["A"]},
        ):
            for name, payload in (
                ("invitacions_sen_plano", {"cantidade": 1}),
                ("reservar_entradas", {"zona": "central", "entradas": [{"row": 1, "seat": 1}]}),
            ):
                response = self.client.generic(
                    "PUT" if name == "invitacions_sen_plano" else "POST",
                    reverse(name, args=[self.evento.id]),
                    json.dumps({**payload, **answers}), content_type="application/json",
                )
                self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(ReservaButaca.objects.exists())

    def test_events_without_questions_and_organizer_invitations_remain_supported(self):
        self.evento.pregunta1 = ""
        self.evento.resposta1 = []
        self.evento.pregunta2 = ""
        self.evento.resposta2 = []
        self.evento.save()
        url = reverse("invitacions_sen_plano", args=[self.evento.id])
        response = self.client.put(url, {"cantidade": 1}, format="json")
        self.assertEqual(response.status_code, 200, response.data)

        self.evento.pregunta1 = "Pregunta"
        self.evento.resposta1 = ["Si"]
        self.evento.save()
        self.client.force_authenticate(self.organizador)
        response = self.client.put(url, {"cantidade": 1}, format="json")
        self.assertEqual(response.status_code, 200, response.data)


class PdfListadoRespostasTests(TestCase):
    def setUp(self):
        self.organizador = get_user_model().objects.create_user(
            username="pdf-org", email="pdf-org@example.com", password="test"
        )
        self.evento = Evento.objects.create(
            organizador=self.organizador,
            tipo_evento="Concerto",
            nome_evento="Evento",
            descripcion_evento="Descrición",
            data_evento=timezone.now() + timedelta(days=30),
            entradas_venta=10,
        )
        self.client = APIClient()
        self.url = reverse("descargar_pdf_listado", args=[self.evento.id])

    def test_listado_requires_event_organizer(self):
        self.assertIn(self.client.get(self.url).status_code, (401, 403))
        other = get_user_model().objects.create_user(
            username="other", email="other@example.com", password="test"
        )
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.client.force_authenticate(self.organizador)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_pdf_displays_both_answers_for_each_layout(self):
        self.client.force_authenticate(self.organizador)
        for zona in ("sen-plano", "central"):
            with self.subTest(zona=zona):
                ReservaButaca.objects.create(
                    evento=self.evento, zona=zona, fila=1 if zona == "central" else None,
                    butaca=1 if zona == "central" else None,
                    tipo_reserva=ReservaButaca.TIPO_RESERVA_VENTA,
                    estado=ReservaButaca.ESTADO_CONFIRMADO, nome_titular="Asistente",
                    pregunta1="Talla?", resposta1=["XL", "S"],
                    pregunta2="Nota?", resposta2=["Texto <libre> & especial"],
                )
                response = self.client.get(self.url)
                self.assertEqual(response.status_code, 200)
                reader = PdfReader(BytesIO(response.content))
                text = "\n".join(page.extract_text() for page in reader.pages)
                for value in ("Respostas", "Talla?", "XL, S", "Nota?", "Texto <libre> & especial"):
                    self.assertIn(value, text)
                self.assertGreater(float(reader.pages[0].mediabox.width), float(reader.pages[0].mediabox.height))
                ReservaButaca.objects.all().delete()

    def test_long_response_spans_pages_without_losing_text(self):
        ReservaButaca.objects.create(
            evento=self.evento, zona="sen-plano", tipo_reserva=ReservaButaca.TIPO_RESERVA_VENTA,
            estado=ReservaButaca.ESTADO_CONFIRMADO, pregunta1="Nota?",
            resposta1=["Inicio " + "texto " * 1200 + "finalunico"],
        )
        self.client.force_authenticate(self.organizador)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        reader = PdfReader(BytesIO(response.content))
        text = "\n".join(page.extract_text() for page in reader.pages)
        self.assertGreater(len(reader.pages), 1)
        self.assertIn("Inicio", text)
        self.assertIn("finalunico", text)

    def test_old_events_keep_portrait_layout_without_answer_column(self):
        ReservaButaca.objects.create(
            evento=self.evento, zona="sen-plano", tipo_reserva=ReservaButaca.TIPO_RESERVA_VENTA,
            estado=ReservaButaca.ESTADO_CONFIRMADO,
        )
        self.client.force_authenticate(self.organizador)
        response = self.client.get(self.url)
        reader = PdfReader(BytesIO(response.content))
        self.assertNotIn("Respostas", reader.pages[0].extract_text())
        self.assertLess(float(reader.pages[0].mediabox.width), float(reader.pages[0].mediabox.height))

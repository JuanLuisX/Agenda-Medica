import requests

BASE_URL = "http://127.0.0.1:5001"


class AgendaAPI:
    @staticmethod
    def obtener_pacientes():
        res = requests.get(f"{BASE_URL}/pacientes", timeout=5)
        res.raise_for_status()
        return res.json()

    @staticmethod
    def registrar_paciente(nombre, cedula, telefono=""):
        res = requests.post(
            f"{BASE_URL}/pacientes",
            json={"nombre": nombre, "cedula": cedula, "telefono": telefono},
            timeout=5,
        )
        return res.status_code, res.json()

    @staticmethod
    def obtener_medicos():
        res = requests.get(f"{BASE_URL}/medicos", timeout=5)
        res.raise_for_status()
        return res.json()

    @staticmethod
    def registrar_medico(nombre, especialidad):
        res = requests.post(
            f"{BASE_URL}/medicos",
            json={"nombre": nombre, "especialidad": especialidad},
            timeout=5,
        )
        return res.status_code, res.json()

    @staticmethod
    def obtener_citas():
        res = requests.get(f"{BASE_URL}/citas", timeout=5)
        res.raise_for_status()
        return res.json()

    @staticmethod
    def agendar_cita(paciente_id, medico_id, fecha, hora, motivo=""):
        res = requests.post(
            f"{BASE_URL}/citas",
            json={
                "paciente_id": paciente_id,
                "medico_id": medico_id,
                "fecha": fecha,
                "hora": hora,
                "motivo": motivo,
            },
            timeout=5,
        )
        return res.status_code, res.json()

    @staticmethod
    def completar_cita(cita_id):
        res = requests.patch(
            f"{BASE_URL}/citas/{cita_id}/estado",
            json={"estado": "Completada"},
            timeout=5,
        )
        return res.status_code, res.json()

    @staticmethod
    def cancelar_cita(cita_id):
        res = requests.delete(f"{BASE_URL}/citas/{cita_id}", timeout=5)
        return res.status_code, res.json()
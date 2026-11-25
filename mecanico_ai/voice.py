import io
import os
from typing import Optional, Union
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

# Prompt inicial para Whisper con vocabulario técnico automotriz y de taller mecánico
PROMPT_VOCABULARIO_TALLER = (
    "Transcripción de recepcionista en taller mecánico automotriz. Términos clave: "
    "cliente, placas, modelo, marca, año, orden de servicio, presupuesto, "
    "balatas, frenos, clutch, suspensión, afinación, bujías, aceite sintético 5W-30, "
    "amortiguadores, radiador, bomba de agua, alternador, batería, kilometraje, inventario."
)


class VoiceTranscriber:
    def __init__(self, api_key: Optional[str] = None, model: str = "whisper-large-v3-turbo"):
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("No se encontró GROQ_API_KEY en las variables de entorno.")
        self.client = Groq(api_key=self.api_key)
        self.model = model

    def transcribir_audio(self, audio_data: Union[bytes, io.BytesIO], filename: str = "audio.wav") -> str:
        """
        Transcribe un archivo de audio o buffer en memoria (WAV, MP3, WebM)
        usando Whisper en Groq a ultra-alta velocidad.
        """
        try:
            if isinstance(audio_data, io.BytesIO):
                audio_bytes = audio_data.getvalue()
            elif isinstance(audio_data, bytes):
                audio_bytes = audio_data
            else:
                raise TypeError("audio_data debe ser bytes o io.BytesIO")

            if not audio_bytes or len(audio_bytes) < 100:
                return ""

            file_payload = (filename, audio_bytes)

            transcription = self.client.audio.transcriptions.create(
                file=file_payload,
                model=self.model,
                prompt=PROMPT_VOCABULARIO_TALLER,
                language="es",
                temperature=0.0,
            )
            return transcription.text.strip()
        except Exception as e:
            # Fallback a whisper-large-v3 si turbo no estuviera disponible en ese momento
            if "turbo" in self.model:
                try:
                    file_payload = (filename, audio_bytes)
                    transcription = self.client.audio.transcriptions.create(
                        file=file_payload,
                        model="whisper-large-v3",
                        prompt=PROMPT_VOCABULARIO_TALLER,
                        language="es",
                        temperature=0.0,
                    )
                    return transcription.text.strip()
                except Exception as inner_e:
                    raise RuntimeError(f"Error en transcripción de audio: {inner_e}")
            raise RuntimeError(f"Error en transcripción de audio: {e}")

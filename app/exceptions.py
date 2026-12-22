"""Eccezioni di dominio per SalesPulse AI."""


class ApplicazioneError(Exception):
    """Classe base per tutti le eccezioni di dominio del progetto."""


class EmailGiaRegistrataError(ApplicazioneError):
    """Sollevata quando si tenta di registrare un'email già esistente."""


class SkuDuplicatoError(ApplicazioneError):
    """Sollevata quando si tenta di inserire uno SKU già esistente per la stesso utente"""


class RisorsaNonTrovataError(ApplicazioneError):
    """Sollevata quando un record non esiste o non appartiene all'utente corrente."""


class ServizioAINonDisponibileError(ApplicazioneError):
    """Sollevata quando il provider LLM non risponde o restituisce un errore."""

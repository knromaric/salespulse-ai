"""
Modelli (classi pure) di dominio per SalesPulse AI.
"""


class Utente:
    """Rappresenta un utente registratro."""

    def __init__(
        self,
        nome: str,
        email: str,
        password_hash: str,
        id: int | None = None,
    ):
        if len(nome.strip()) < 2:
            raise ValueError("Il nome deve contenere almeno 2 caratteri.")
        if "@" not in email:
            raise ValueError("Indirizzo email non valido.")

        self.id = id
        self.nome = nome.strip()
        self.email = email.strip().lower()
        self.password_hash = password_hash

    def __repr__(self) -> str:
        return f"Utente(id={self.id}, nome={self.nome!r}, email={self.email!r})"


class Prodotto:
    """Rappresenta un prodotto"""

    def __init__(
        self,
        utente_id: int,
        sku: str,
        nome: str,
        categoria: str,
        prezzo: float,
        giacenza: int = 0,
        id: int | None = None,
    ):
        if not sku.strip():
            raise ValueError("Lo SKU è obbligatorio.")
        if not nome.strip():
            raise ValueError("Il nome del prodotto è obbligatorio.")
        if not categoria.strip():
            raise ValueError("La categoria è obbligatoria.")
        if prezzo <= 0:
            raise ValueError("Il prezzo deve essere maggiore di zero.")
        if giacenza < 0:
            raise ValueError("La giacenza non può essere negativa.")

        self.id = id
        self.utente_id = utente_id
        self.sku = sku.strip().upper()
        self.nome = nome.strip()
        self.categoria = categoria.strip()
        self.prezzo = round(float(prezzo), 2)
        self.giacenza = int(giacenza)

    def __repr__(self) -> str:
        return (
            f"Prodotto(id={self.id}, sku={self.sku!r}, "
            f"nome={self.nome!r}, prezzo={self.prezzo}, giacenza={self.giacenza})"
        )


class Ordine:
    """Rappresenta un ordine di un prodotto."""

    STATI_VALIDI = {"PAGATO", "SPEDITO", "CONSEGNATO", "ANNULLATO"}

    def __init__(
        self,
        utente_id: int,
        prodotto_id: int,
        quantita: int,
        prezzo_unitario: float,
        stato: str = "PAGATO",
        data_ordine: str | None = None,
        id: int | None = None,
    ):
        if quantita <= 0:
            raise ValueError("La quantità deve essere maggiore di zero.")
        if prezzo_unitario <= 0:
            raise ValueError("Il prezzo unitario deve essere maggiore di zero.")
        if stato.upper() not in self.STATI_VALIDI:
            raise ValueError(
                f"Stato non valido: {stato!r}. " f"Valori ammessi: {self.STATI_VALIDI}"
            )

        self.id = id
        self.utente_id = utente_id
        self.prodotto_id = prodotto_id
        self.quantita = int(quantita)
        self.prezzo_unitario = round(float(prezzo_unitario), 2)
        self.data_ordine = data_ordine
        self.stato = stato.upper()

    @property
    def totale(self) -> float:
        """Calcola il totale dell'ordine (quantità × prezzo unitario)."""
        return round(self.quantita * self.prezzo_unitario, 2)

    def __repr__(self) -> str:
        return (
            f"Ordine(id={self.id}, prodotto_id={self.prodotto_id}, "
            f"quantita={self.quantita}, totale={self.totale}, stato={self.stato!r})"
        )

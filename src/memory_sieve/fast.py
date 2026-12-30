"""Hızlı süzgeç: Claude küçük soruları cevaplar, kararı kod verir."""

from typing import Literal

Relation = Literal["cevaplar", "yarayabilir", "alakasız"]

MISSING_LIMIT = 3  # bu kadar not çağrısı cevapsızsa aramanın sonucu kullanılır


def decide(topic_clear: bool | None, relations: dict[int, Relation | None]) -> list[int] | None:
    """Hangi notlar geçsin?

    topic_clear: "konu belli mi?" cevabı; None = cevap gelmedi.
    relations: not numarası -> cevap, ör. {1: "alakasız", 2: None, 3: "yarayabilir"}
    Dönen: geçen numaralar, [] = hiçbiri, None = aramanın sonucunu kullan.
    """
    if topic_clear is False:
        return []

    missing = [n for n, relation in relations.items() if relation is None]
    if len(missing) >= MISSING_LIMIT:
        return None

    return [n for n, relation in relations.items() if relation != "alakasız"]

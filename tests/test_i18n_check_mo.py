"""``scripts/i18n_check.py`` compara el contenido del ``.mo``, no sus bytes (la cabecera lleva la versión de Babel)."""
import importlib.util
import io
import re
from pathlib import Path

from babel.messages.catalog import Catalog
from babel.messages.mofile import write_mo

_RUTA = Path(__file__).resolve().parents[1] / "scripts" / "i18n_check.py"
_spec = importlib.util.spec_from_file_location("i18n_check", _RUTA)
i18n_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(i18n_check)


def _catalogo(traduccion: str = "Hello") -> Catalog:
    cat = Catalog(locale="en")
    cat.add("Hola", traduccion)
    cat.add("Adiós", "Bye")
    return cat


def _escribir_mo(cat: Catalog, ruta: Path) -> None:
    buf = io.BytesIO()
    write_mo(buf, cat)
    ruta.write_bytes(buf.getvalue())


def test_el_mo_corresponde_aunque_cambie_la_version_de_babel_de_la_cabecera(tmp_path):
    """Un ``.mo`` compilado con otra versión de Babel (otra cabecera ``Generated-By``) sigue correspondiendo al ``.po``."""
    cat = _catalogo()
    mo = tmp_path / "pccpy.mo"
    _escribir_mo(cat, mo)
    antes = mo.read_bytes()
    # misma longitud (las tablas del .mo llevan desplazamientos): solo cambian los dígitos de la versión
    mo.write_bytes(re.sub(rb"(Generated-By: Babel )(\S+)", lambda m: m.group(1) + b"0" * len(m.group(2)), antes))
    assert mo.read_bytes() != antes
    assert i18n_check.mo_corresponde(cat, mo)


def test_el_mo_no_corresponde_si_cambia_una_traduccion(tmp_path):
    """Si una traducción del ``.po`` cambia y el ``.mo`` no se recompiló, la comprobación falla."""
    mo = tmp_path / "pccpy.mo"
    _escribir_mo(_catalogo("Hello"), mo)
    assert not i18n_check.mo_corresponde(_catalogo("Hi"), mo)


def test_el_mo_no_corresponde_si_falta_un_texto(tmp_path):
    """Si el ``.po`` tiene un texto más que el ``.mo``, la comprobación falla."""
    mo = tmp_path / "pccpy.mo"
    _escribir_mo(_catalogo(), mo)
    cat = _catalogo()
    cat.add("Nuevo", "New")
    assert not i18n_check.mo_corresponde(cat, mo)

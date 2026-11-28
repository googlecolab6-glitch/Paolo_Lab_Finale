import bz2

import pytest

XML = """<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.11/">
  <page><title>Cividale del Friuli</title><ns>0</ns><id>1</id>
    <revision><text>Testo di Cividale.</text></revision></page>
  <page><title>Trst</title><ns>0</ns><id>2</id><redirect title="Trieste" />
    <revision><text>#REDIRECT [[Trieste]]</text></revision></page>
  <page><title>Utente:Mario</title><ns>2</ns><id>3</id>
    <revision><text>Pagina utente.</text></revision></page>
</mediawiki>
"""


@pytest.fixture
def dump_piccolo(tmp_path):
    percorso = tmp_path / "piccolo.xml.bz2"
    percorso.write_bytes(bz2.compress(XML.encode("utf-8")))
    return percorso

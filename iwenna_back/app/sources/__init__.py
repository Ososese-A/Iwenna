from app.sources.SEC_filings import SEC_filings
from app.sources.World_Bank import World_Bank

# To add a source: write one Source_base subclass in its own file, then list it here.
SOURCES = (World_Bank, SEC_filings)

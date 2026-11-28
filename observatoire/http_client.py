import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import requests

from observatoire.config import DELAI_WOURI, USER_AGENT


class ClientHTTPPoli:
    """Client HTTP qui respecte robots.txt, les délais de politesse et Retry-After (429)."""

    def __init__(self, user_agent: str = USER_AGENT, delai_defaut: float = DELAI_WOURI):
        self.user_agent = user_agent
        self.delai_defaut = delai_defaut
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent})

        self._robots_cache: dict[str, tuple[RobotFileParser, float]] = {}
        self._dernier_appel: dict[str, float] = {}

        # Compteurs pour le rapport (question 3)
        self.nb_requetes = 0
        self.nb_429 = 0

    def _charger_robots(self, url: str) -> tuple[RobotFileParser, float]:
        parsed = urlparse(url)
        origine = f"{parsed.scheme}://{parsed.netloc}"
        if origine in self._robots_cache:
            return self._robots_cache[origine]

        rp = RobotFileParser()
        delai = self.delai_defaut
        try:
            resp = self.session.get(f"{origine}/robots.txt", timeout=15)
            if "127.0.0.1" in origine or "localhost" in origine:
                self.nb_requetes += 1
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
                cd = rp.crawl_delay(self.user_agent) or rp.crawl_delay("*")
                if cd is not None:
                    delai = max(float(cd), self.delai_defaut)
            else:
                rp.parse([])
        except requests.RequestException:
            rp.parse([])

        self._robots_cache[origine] = (rp, delai)
        return rp, delai

    def _attendre(self, hote: str, delai: float) -> None:
        dernier = self._dernier_appel.get(hote)
        if dernier is not None:
            ecoule = time.monotonic() - dernier
            if ecoule < delai:
                time.sleep(delai - ecoule)
        self._dernier_appel[hote] = time.monotonic()

    def get(
        self,
        url: str,
        *,
        params: dict | None = None,
        headers: dict | None = None,
        respecter_robots: bool = True,
        delai_min: float | None = None,
        compter_wouri: bool = True,
        max_essais: int = 4,
    ) -> requests.Response:
        parsed = urlparse(url)
        hote = parsed.netloc
        delai = self.delai_defaut if delai_min is None else delai_min

        if respecter_robots:
            rp, delai_robots = self._charger_robots(url)
            if not rp.can_fetch(self.user_agent, url):
                raise PermissionError(f"Interdit par robots.txt : {url}")
            delai = max(delai, delai_robots)

        for essai in range(1, max_essais + 1):
            self._attendre(hote, delai)
            try:
                resp = self.session.get(url, params=params, headers=headers, timeout=20)
            except requests.RequestException:
                if essai == max_essais:
                    raise
                time.sleep(2 * essai)
                continue

            if compter_wouri:
                self.nb_requetes += 1

            if resp.status_code == 429:
                if compter_wouri:
                    self.nb_429 += 1
                attente = float(resp.headers.get("Retry-After", "2"))
                time.sleep(max(attente, 2.0))
                continue

            if 500 <= resp.status_code < 600 and essai < max_essais:
                time.sleep(2 * essai)
                continue

            return resp

        raise RuntimeError(f"Échec après {max_essais} tentatives sur {url}")
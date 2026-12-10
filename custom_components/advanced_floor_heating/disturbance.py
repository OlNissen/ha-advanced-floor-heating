"""Værn mod hurtige stigninger på rumføleren (sol på føleren, et TV foran den og lignende).

Gulvvarme kan ikke løfte et rum flere tiendedele på en halv time, så et hurtigt hop kommer fra
noget andet. Mens hoppet står på, regulerer rummet efter temperaturen fra før hoppet. Har rummet
en reserveføler, flytter værdien sig lige så meget op eller ned, som reserven gør.
"""
from .const import (
    SPIKE_HISTORY_HOURS, SPIKE_MAX_HOURS, SPIKE_RELEASE, SPIKE_RISE, SPIKE_WINDOW_MIN,
)


class SpikeGuard:
    def __init__(self):
        self.reset()

    def reset(self):
        self._samples = []       # (tid, rumføler, reserveføler)
        self._since = None       # hvornår det igangværende hop blev opdaget
        self._base = 0.0         # rumføleren før hoppet
        self._backup_base = None
        self.ignored = 0.0       # hvor mange grader der lige nu ses bort fra

    @property
    def active(self):
        return self._since is not None

    @staticmethod
    def _trusted(value, base, backup, backup_base):
        if backup is not None and backup_base is not None:
            base += backup - backup_base
        return min(value, base)

    def update(self, now, value, backup=None):
        """Returnér den temperatur, der skal reguleres efter. `now` er sekunder (monotont ur)."""
        if self._since is not None:
            trusted = self._trusted(value, self._base, backup, self._backup_base)
            elevated = value > self._base + SPIKE_RELEASE and value - trusted > SPIKE_RELEASE
            if elevated and now - self._since < SPIKE_MAX_HOURS * 3600:
                self.ignored = value - trusted
                return trusted
            # Faldet tilbage, bekræftet af reserven, eller varet så længe, at den må være ægte
            self.reset()

        last = self._samples[-1] if self._samples else None
        if last is None or value != last[1] or backup != last[2] or now - last[0] >= 60:
            self._samples.append((now, value, backup))
        oldest = now - SPIKE_HISTORY_HOURS * 3600
        while len(self._samples) > 1 and self._samples[1][0] <= oldest:
            self._samples.pop(0)

        base, backup_base = self._baseline(now)
        if value - base >= SPIKE_RISE - 1e-6:
            trusted = self._trusted(value, base, backup, backup_base)
            if value - trusted > SPIKE_RELEASE:
                self._samples = []
                self._since, self._base, self._backup_base = now, base, backup_base
                self.ignored = value - trusted
                return trusted
        return value

    def _baseline(self, now):
        """Niveauet før et muligt hop: det laveste i vinduet, men ikke under snittet før vinduet.

        Snittet gør, at en føler, der blot retter sig efter et dyk (udluftning), ikke regnes som hop.
        """
        cut = now - SPIKE_WINDOW_MIN * 60
        older = [s for s in self._samples if s[0] < cut]
        recent = [s for s in self._samples if s[0] >= cut]
        if older:
            recent.insert(0, (cut, older[-1][1], older[-1][2]))
        low = min(reversed(recent), key=lambda s: s[1])
        base = low[1]
        if older:
            start = max(older[0][0], now - SPIKE_HISTORY_HOURS * 3600)
            if cut > start:
                ends = [s[0] for s in older[1:]] + [cut]
                total = sum(s[1] * max(0.0, end - max(start, s[0])) for s, end in zip(older, ends))
                base = max(base, total / (cut - start))
        return base, low[2]

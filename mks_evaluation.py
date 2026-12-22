"""Kennzahlen und Verdikte (Stück 6: Schwere Gleichungssysteme, Market Split). Jedes Verdikt ist eine reine Funktion `verdict_*(…) -> (Art, Text)` mit Art in
{"success", "info", "warning"}; die App ruft `getattr(st, Art)(Text)`. Zahlen im Text stammen aus den Argumenten (live gerechnet) oder aus den Aggregaten der eingefrorenen Datei.

Konventionen: **Gitter** = Menge aller ganzzahligen Kombinationen der Basisvektoren (nicht Raster); jeder Satz mit δ nennt es (Vorgabe der Linie: δ = 99/100);
„entschieden“ heißt: der Löser hat innerhalb des Zeitlimits „zulässig“ oder „unzulässig“ gemeldet, und die Antwort stimmt mit der exakten Zählung überein (bei „zulässig“
ist die gelieferte Lösung exakt gegen A x = d geprüft); „am Limit“ heißt **nicht entschieden**. Zähleinheiten nie über Verfahren hinweg vergleichen."""

import math
import statistics

import mks_constants as C

LOESER = ("highs_direkt", "highs_umf", "cpsat_direkt", "cpsat_umf")
LOESER_NAME = {"highs_direkt": "HiGHS direkt", "highs_umf": "HiGHS umformuliert", "cpsat_direkt": "CP-SAT direkt", "cpsat_umf": "CP-SAT umformuliert"}
GRUPPEN = ("cornuejols_unzulaessig", "cornuejols_zulaessig", "geplant")
GRUPPEN_NAME = {"cornuejols_unzulaessig": "Cornuéjols, unzulässig", "cornuejols_zulaessig": "Cornuéjols, zulässig", "geplant": "geplant"}


# --- Formate ---------------------------------------------------------------------------------------------------------------------------------

def zahl(x, stellen=2):
    """Zahl mit deutschem Dezimalkomma und Tausenderpunkt (ganze Zahlen ohne Nachkommastellen)."""
    if isinstance(x, int) or (isinstance(x, float) and x.is_integer() and abs(x) >= 1000):
        return f"{int(x):,}".replace(",", ".")
    s = f"{x:,.{stellen}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def knoten_text(wert, untergrenze=False):
    """Knotenzahl; „mindestens“, wenn ein Deckel erreicht wurde. Halbe Werte (Median) mit Komma."""
    if isinstance(wert, float) and not wert.is_integer():
        s = zahl(wert, 1)
    else:
        s = zahl(int(wert))
    return ("mindestens " if untergrenze else "") + s


def prozent(k, n, stellen=1):
    return "–" if n == 0 else zahl(100.0 * k / n, stellen) + " %"


def wilson(k, n, z=1.96):
    """95-%-Intervall (Wilson) für den Anteil k von n, in Prozent (untere, obere Grenze)."""
    if n == 0:
        return (0.0, 100.0)
    p = k / n
    nenner = 1 + z * z / n
    mitte = (p + z * z / (2 * n)) / nenner
    halb = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / nenner
    return (100.0 * max(0.0, mitte - halb), 100.0 * min(1.0, mitte + halb))


def median(werte):
    return statistics.median(werte) if werte else None


# --- Aggregate der eingefrorenen Hauptmessung --------------------------------------------------------------------------------------------------

def gruppe_von(r):
    """Gruppe eines Datensatzes: geplant, oder Cornuéjols getrennt nach der exakten Zählung (zulässig = mindestens eine Lösung)."""
    if r["ziel"] == "geplant":
        return "geplant"
    return "cornuejols_zulaessig" if r["wahrheit"] > 0 else "cornuejols_unzulaessig"


def aufz_fertig(r):
    """Die Aufzählung ist fertig, wenn sie nicht am Knotendeckel endete (und dann stimmt ihre Lösungszahl mit der exakten Zählung überein, siehe Tests)."""
    return not r["enum"]["abgebrochen"]


def _zaehle(rows):
    z = {"instanzen": len(rows), "falsch": 0, "aufz": sum(1 for r in rows if aufz_fertig(r)), "aufz_falsch": sum(1 for r in rows if aufz_fertig(r) and not r["enum_stimmt"])}
    for s in LOESER:
        z[s] = sum(1 for r in rows if r.get(s) and r[s]["urteil"] == "richtig")
        z[s + "_limit"] = sum(1 for r in rows if r.get(s) and r[s]["urteil"] == "limit")
        z["falsch"] += sum(1 for r in rows if r.get(s) and r[s]["urteil"] == "falsch")
    return z


def entscheidungen(split):
    """Tabelle 1: je (m, Gruppe) die Zahl der Instanzen und wie viele jede Spalte entschied."""
    out = []
    for m in sorted({r["m"] for r in split}):
        for g in GRUPPEN:
            rows = [r for r in split if r["m"] == m and gruppe_von(r) == g]
            if rows:
                out.append({"m": m, "n": rows[0]["n"], "gruppe": g, **_zaehle(rows)})
    return out


def gesamt_je_m(split):
    """Alle Instanzen eines m zusammen (nur Zählungen, kein Mittelwert): {m: Zählung}."""
    out = {}
    for m in sorted({r["m"] for r in split}):
        rows = [r for r in split if r["m"] == m]
        out[m] = {"n": rows[0]["n"], "limit_s": rows[0]["limit_s"], "cornuejols": sum(1 for r in rows if r["ziel"] == "cornuejols"),
                  "geplant": sum(1 for r in rows if r["ziel"] == "geplant"), **_zaehle(rows)}
    return out


def _stat(werte, n):
    """Aufwand der fertigen Läufe: Median und Maximum; `am_limit` = Läufe ohne Entscheidung (ohne Wert)."""
    return {"n": n, "fertig": len(werte), "am_limit": n - len(werte), "median": median(werte), "maximum": max(werte) if werte else None}


def aufwand(split):
    """Tabelle 2: je (m, Gruppe) der Aufwand je Verfahren in seiner eigenen Einheit (Median und Maximum über die **entschiedenen** Läufe)."""
    out = []
    for m in sorted({r["m"] for r in split}):
        for g in GRUPPEN:
            rows = [r for r in split if r["m"] == m and gruppe_von(r) == g]
            if not rows:
                continue
            n = len(rows)
            z = {"m": m, "n": rows[0]["n"], "gruppe": g, "instanzen": n}
            z["highs_direkt"] = _stat([r["highs_direkt"]["knoten"] for r in rows if r["highs_direkt"]["urteil"] == "richtig"], n)
            z["highs_umf"] = _stat([r["highs_umf"]["knoten"] for r in rows if r.get("highs_umf") and r["highs_umf"]["urteil"] == "richtig"], n)
            z["cpsat_direkt"] = _stat([r["cpsat_direkt"]["verzweigungen"] for r in rows if r["cpsat_direkt"]["urteil"] == "richtig"], n)
            z["cpsat_umf"] = _stat([r["cpsat_umf"]["verzweigungen"] for r in rows if r.get("cpsat_umf") and r["cpsat_umf"]["urteil"] == "richtig"], n)
            z["aufz"] = _stat([r["enum"]["knoten"] for r in rows if aufz_fertig(r)], n)
            z["zeit_highs_direkt"] = median([r["highs_direkt"]["zeit"] for r in rows])
            z["zeit_highs_umf"] = median([r["highs_umf"]["zeit"] for r in rows if r.get("highs_umf")])
            z["zeit_lll"] = median([r["ahl"]["zeit"] for r in rows if r.get("ahl")])
            z["zeit_enum"] = median([r["enum"]["zeit"] for r in rows if r.get("enum")])
            z["limit_s"] = rows[0]["limit_s"]
            out.append(z)
    return out


def zelle(s):
    """Tabellenzelle: Median [Maximum] der entschiedenen Läufe, „Limit“, wenn keiner entschied, mit Zahl der entschiedenen, wenn nicht alle."""
    if s["fertig"] == 0:
        return "Limit"
    text = f"{knoten_text(s['median'])} [{knoten_text(s['maximum'])}]"
    if s["am_limit"]:
        text += f" ({s['fertig']} von {s['n']} entschieden)"
    return text


def zeit_zelle(sekunden, limit_s):
    """Median der Rechenzeit über alle Läufe (am Limit zählt die Wartezeit); ab 95 % des Limits „Limit“. Größenordnung, kein Testwert."""
    if sekunden is None:
        return "–"
    return "Limit" if sekunden >= 0.95 * limit_s else zahl(sekunden, 2 if sekunden >= 0.1 else 3)


def knoten_vergleich(split, m, ziel):
    """HiGHS-Knoten je Instanz, direkt gegen umformuliert, **nur wo beide entschieden**: (weniger, gleich, mehr) nach der Umformulierung und die Zahl der Paare."""
    w = g = me = 0
    for r in split:
        if r["m"] == m and r["ziel"] == ziel and r["highs_direkt"]["urteil"] == "richtig" and r.get("highs_umf") and r["highs_umf"]["urteil"] == "richtig":
            a, b = r["highs_direkt"]["knoten"], r["highs_umf"]["knoten"]
            w += b < a
            g += b == a
            me += b > a
    return w, g, me, w + g + me


def knotenfaktoren(split, m, gruppe):
    """Je Instanz (beide entschieden) der Quotient HiGHS-Knoten direkt ÷ umformuliert (umformuliert 0 zählt als 1); (kleinster, größter, Median, Paare)."""
    q = []
    for r in split:
        if r["m"] == m and gruppe_von(r) == gruppe and r["highs_direkt"]["urteil"] == "richtig" and r.get("highs_umf") and r["highs_umf"]["urteil"] == "richtig":
            q.append(r["highs_direkt"]["knoten"] / max(1, r["highs_umf"]["knoten"]))
    return (min(q), max(q), median(q), len(q)) if q else None


# --- Verdikte -----------------------------------------------------------------------------------------------------------------------------------

def verdict_wand(m, ges):
    """Experiment 1, Teil Löser: wie viele Instanzen jedes Verfahren bei diesem m innerhalb des Limits entschied (nur Zählungen, getrennt nach Spalte)."""
    if m not in ges:
        return "info", (f"Für m = {m} gibt es keine eingefrorene Löser-Messung (die Tabellen beginnen bei m = 3). Live rechnet die Demo bei m = {m} Kern, Sondierlösung "
                        "und Aufzählung; die Löser stehen erst ab m = 3 in den Tabellen.")
    g = ges[m]
    n = g["instanzen"]
    text = (f"**m = {m} ({g['n']} Variablen), {n} Instanzen** ({g['cornuejols']} Cornuéjols, {g['geplant']} geplant), Limit {zahl(g['limit_s'], 0)} s, ein Thread, Feststellung „zulässig oder nicht“: "
            f"**HiGHS direkt {g['highs_direkt']} von {n}**, **CP-SAT direkt {g['cpsat_direkt']} von {n}** entschieden; nach der Umformulierung (δ = 99/100) "
            f"HiGHS {g['highs_umf']} von {n}, CP-SAT {g['cpsat_umf']} von {n}; die **Aufzählung im Gitter {g['aufz']} von {n}**. "
            f"Wer am Limit endet, hat nicht entschieden. {g['falsch'] + g['aufz_falsch']} Antworten widersprachen der exakten Zählung.")
    umf = min(g["highs_umf"], g["cpsat_umf"])
    direkt = min(g["highs_direkt"], g["cpsat_direkt"])
    if umf * 2 < n:
        art = "warning"
        text += " Auch nach der Umformulierung entscheidet mindestens ein Löser weniger als die Hälfte: die Umformulierung allein reicht hier nicht."
    elif umf == n and direkt < n:
        art = "success"
        text += " Die Umformulierung macht die Aufgaben für beide Löser entscheidbar."
    else:
        art = "info"
        text += " Hier entscheiden schon die direkten Läufe viele Aufgaben."
    return art, text


def verdict_geplant_gegenfall(split, m=3):
    """Gegenfall zu „die Umformulierung hilft“: bei geplanten Aufgaben (Lösung existiert) spart sie bei kleinem m oft nichts."""
    w, g, me, p = knoten_vergleich(split, m, "geplant")
    if p == 0:
        return "info", f"Bei m = {m} und geplantem Ziel gibt es kein Paar, bei dem beide Läufe entschieden."
    text = (f"Geplante Aufgaben, m = {m}: HiGHS braucht nach der Umformulierung weniger Knoten in {w}, gleich viele in {g}, mehr in {me} von {p} Instanzen "
            "(Paare, bei denen beide Läufe entschieden).")
    return ("info" if w < p else "success"), text


def verdict_instanz(a):
    """Experiment 1, live: was die Verfahren auf **dieser** Instanz zählen, jedes in seiner eigenen Einheit (keine Rangfolge)."""
    kopf = f"m = {a.m}, n = {a.n} Variablen, Ziel {'geplant' if a.ziel == 'geplant' else 'Cornuéjols'}, Einträge 0 … {a.amax}."
    if a.fehler:
        return "warning", f"{kopf} {a.fehler}. Die Umformulierung ist hier nicht möglich (bei diesen Gewichten N₁, N₂ oder weil A x = d keine ganzzahlige Lösung hat); die Aufzählung entfällt."
    teile = [f"Umformulierung: Kern mit {a.kerndimension} Zeilen (größter Eintrag {zahl(a.max_kern)} gegen {zahl(a.max_A)} in A), {zahl(a.vertauschungen)} Vertauschungen im LLL des Gitters mit {a.n + 1} Zeilen."]
    if a.anzahl is None:
        teile.append("Bei m = 5 rechnet die Demo live nur die Umformulierung; Zählung, Tiefensuche und Aufzählung stehen eingefroren in den Tabellen unten (Aufzählung: Experiment 4).")
        return "info", f"{kopf} " + " ".join(teile)
    wahr = "**keine Lösung**" if a.anzahl == 0 else (f"**{zahl(a.anzahl)} Lösung{'en' if a.anzahl != 1 else ''}**")
    teile.append(f"Exakt gezählt (Meet-in-the-Middle, {zahl(a.teilsummen)} Teilsummen): {wahr}.")
    if a.brute is not None:
        teile.append(f"Brute Force über alle 2^{a.n} = {zahl(2 ** a.n)} Belegungen: {zahl(a.brute)}.")
    ls, kn, ab = a.dfs
    teile.append(f"Tiefensuche mit Summenschranken: {knoten_text(kn, ab)} Knoten" + (f" (Deckel {zahl(C.LIVE_DFS_LIMIT)}, danach nicht mehr gezählt)." if ab else f", {zahl(ls)} Lösungen."))
    if a.enum_abgebrochen:
        teile.append(f"Aufzählung im Gitter: Deckel von {zahl(C.LIVE_ENUM_LIMIT)} Knoten erreicht, mindestens {zahl(a.enum_knoten)} Knoten.")
    else:
        teile.append(f"**Aufzählung im Gitter: {zahl(a.enum_knoten)} Knoten, {zahl(len(a.enum_loesungen))} Blätter**, jedes Blatt ist eine Lösung (Abstand² = n ÷ 4).")
    art = "success" if (not a.enum_abgebrochen and len(a.enum_loesungen) == a.anzahl) else "warning"
    return art, f"{kopf} " + " ".join(teile) + " Die Zahlen haben verschiedene Einheiten (Belegungen, Teilsummen, Knoten) und werden nicht verglichen."


def verdict_zulaessig(rows):
    """Experiment 3: Anteil zulässiger Cornuéjols-Instanzen je m, mit Zähler, Nenner und 95-%-Intervall; steigt mit m, nie mit anderen Gruppen mitteln."""
    if not rows:
        return "info", "Keine Messreihe."
    teile = []
    for r in rows:
        lo, hi = wilson(r["zulaessig"], r["instanzen"])
        teile.append(f"m = {r['m']}: {r['zulaessig']} von {r['instanzen']} ({prozent(r['zulaessig'], r['instanzen'])}, Intervall {zahl(lo, 1)} bis {zahl(hi, 1)} %)")
    ersten, letzten = rows[0], rows[-1]
    l0, h0 = wilson(ersten["zulaessig"], ersten["instanzen"])
    l1, h1 = wilson(letzten["zulaessig"], letzten["instanzen"])
    ueberlappt = not (h0 < l1 or h1 < l0)
    steigt = ersten["zulaessig"] / ersten["instanzen"] < letzten["zulaessig"] / letzten["instanzen"]
    text = "Zulässige Cornuéjols-Instanzen: " + "; ".join(teile) + ". "
    if steigt and not ueberlappt:
        text += f"Der Anteil steigt mit m: die Intervalle von m = {ersten['m']} und m = {letzten['m']} überlappen nicht (benachbarte Intervalle teils schon). "
    elif steigt:
        text += f"Der Anteil ist bei m = {letzten['m']} höher als bei m = {ersten['m']}, die beiden Intervalle überlappen aber. "
    else:
        text += "Hier steigt der Anteil nicht mit m. "
    text += "Zulässige und unzulässige Instanzen werden nie zusammen gemittelt: ihr Aufwand unterscheidet sich."
    return ("info" if not steigt else "success"), text


def verdict_klein(live, klein_split):
    """Experiment 2: kleine Koeffizienten. `live` aus `mks_live.klein_vergleich`, `klein_split` = eingefrorene Läufe mit Einträgen 0 … 9 (geplant, HiGHS)."""
    zl99, zl9 = live[(99, "cornuejols")], live[(9, "cornuejols")]
    p99, p9 = live[(99, "geplant")], live[(9, "geplant")]
    text = (f"Live, m = {C.LIVE_KLEIN_M}, je {zl99['instanzen']} Instanzen: **Cornuéjols zulässig {zl9['zulaessig']} von {zl9['instanzen']} bei 0 … 9** gegen {zl99['zulaessig']} von {zl99['instanzen']} bei 0 … 99. "
            f"Lösungszahl der geplanten Aufgaben im Median {zahl(p9['median_loesungen'], 1)} (0 … 9) gegen {zahl(p99['median_loesungen'], 1)} (0 … 99).")
    sel = [r for r in klein_split if r["ziel"] == "geplant" and r["m"] == 5]
    if sel:
        d = [r["highs_direkt"]["knoten"] for r in sel if r["highs_direkt"]["urteil"] == "richtig"]
        u = [r["highs_umf"]["knoten"] for r in sel if r.get("highs_umf") and r["highs_umf"]["urteil"] == "richtig"]
        am_limit = sum(1 for r in sel if r["highs_direkt"]["urteil"] == "limit")
        text += (f" Eingefroren, m = 5, geplant, {len(sel)} Instanzen mit 0 … 9: HiGHS direkt entschied {len(d)} von {len(sel)} (Median der Knoten {knoten_text(median(d)) if d else '–'}, {am_limit} am Limit), "
                 f"nach der Umformulierung {len(u)} von {len(sel)} (Median {knoten_text(median(u)) if u else '–'}).")
    text += " Ursache nur als Deutung: bei vielen Lösungen findet die Suche schneller eine."
    return "info", text


def verdict_reichweite(m, split, grenze):
    """Experiment 4: wie weit die Aufzählung im Gitter reicht. Deckel = Untergrenze („mindestens“)."""
    ges = gesamt_je_m(split)
    zeilen = []
    for mm in sorted(ges):
        g = ges[mm]
        s = [r["enum"]["knoten"] for r in split if r["m"] == mm and aufz_fertig(r)]
        zeilen.append(f"m = {mm}: {g['aufz']} von {g['instanzen']} fertig" + (f", Median {knoten_text(median(s))} Knoten, Maximum {knoten_text(max(s))}" if s else ""))
    text = "Aufzählung im Gitter (δ = 99/100, Knotendeckel " + zahl(split and daten_limit(split)) + "): " + "; ".join(zeilen) + ". "
    if grenze:
        for mm in sorted({r["m"] for r in grenze}):
            rr = [r for r in grenze if r["m"] == mm]
            fertig = sum(1 for r in rr if not r["abgebrochen"])
            text += f"m = {mm}: {fertig} von {len(rr)} Läufen fertig (Deckel {zahl(rr[0]['limit'])} Knoten, bis dahin {zahl(min(r['loesungen_bis_dahin'] for r in rr))} bis {zahl(max(r['loesungen_bis_dahin'] for r in rr))} Lösungen). "
        text += "Die Aufzählung zählt **alle** Lösungen; „beim ersten Blatt stoppen“ ist leichter und hier nicht gemessen."
    art = "info"
    if m in ges and ges[m]["aufz"] == ges[m]["instanzen"] and grenze and all(r["abgebrochen"] for r in grenze):
        art = "success"
    return art, text


def daten_limit(split):
    """Knotendeckel der Aufzählung in der Hauptmessung (aus der Datei, nicht aus dem Code)."""
    import mks_eingefroren as FZ
    return FZ.daten()["enum_limit"]


def frobenius_zaehlung(frob):
    """Frobenius, eingefroren: je (Klasse, g) Zählung der entschiedenen Läufe je Verfahren (g = F nicht bestellbar, g = F + 1 bestellbar)."""
    out = {}
    for klasse in ("mittel", "gross"):
        for tag in ("F", "F1"):
            rows = [r for r in frob if r["klasse"] == klasse]
            z = {"instanzen": len(rows), "schur_ok": sum(1 for r in rows if r["schur_ok"])}
            for verf in ("highs_direkt", "cpsat_direkt", "highs_umf"):
                laeufe = [r.get(f"{verf}_{tag}") for r in rows]
                z[verf] = sum(1 for x in laeufe if x and x["urteil"] == "richtig")
                z[verf + "_limit"] = sum(1 for x in laeufe if x and x["urteil"] == "limit")
                z[verf + "_falsch"] = sum(1 for x in laeufe if x and x["urteil"] == "falsch")
            out[(klasse, tag)] = z
    return out


def _gebinde_fazit(zf, z1, n):
    """Ein Satz aus den Zählungen: welche Löser entscheiden beide Fragen (g = F und g = F + 1) in allen Instanzen direkt, welche erst umformuliert."""
    direkt = [name for name, k in (("HiGHS", "highs_direkt"), ("CP-SAT", "cpsat_direkt")) if zf[k] == n and z1[k] == n]
    nicht = [name for name, k in (("HiGHS", "highs_direkt"), ("CP-SAT", "cpsat_direkt")) if not (zf[k] == n and z1[k] == n)]
    umf = zf["highs_umf"] == n and z1["highs_umf"] == n
    if not nicht:
        return "In dieser Klasse entscheiden beide Löser alle Fragen schon direkt; die Umformulierung spart hier keine Entscheidung."
    satz = f"Direkt entscheiden {' und '.join(direkt)} alle Fragen" if direkt else "Direkt entscheidet keiner der beiden Löser alle Fragen"
    satz += f"; {' und '.join(nicht)} nicht alle"
    return satz + (", HiGHS nach der Umformulierung alle." if umf else ", HiGHS nach der Umformulierung auch nicht alle.")


def verdict_gebinde(g, frob_zaehlung, klasse):
    """Experiment 5: Frobenius-Zahl und „geht g?“ (live oder aus der Messung), danach die eingefrorene Löserzählung der Klasse."""
    kopf = (f"Gebinde {', '.join(zahl(v) for v in g.a)}: **F = {zahl(g.F)}** (Schranke von Schur {zahl(g.schur)}, F ≤ Schranke: {'ja' if g.F <= g.schur else 'nein'}"
            + (f"; Restklassenverfahren: {zahl(g.pops)} Heap-Pops" if g.live_F else "; F aus der eingefrorenen Messung") + "). "
            f"g = F ist nicht bestellbar, g = F + 1 ist bestellbar. Kern der Gleichung a·x = g: {len(g.kern_F)} Zeilen, größter Eintrag {zahl(max(abs(v) for z in g.kern_F for v in z))} (g = F).")
    zf, z1 = frob_zaehlung[(klasse, "F")], frob_zaehlung[(klasse, "F1")]
    n = zf["instanzen"]
    text = (f"{kopf} Eingefroren, Klasse „{'mittel' if klasse == 'mittel' else 'groß'}“ ({n} Instanzen, 5 s je Löser, ein Thread), Entscheidungen „lässt sich g bestellen?“: "
            f"g = F: HiGHS direkt {zf['highs_direkt']} von {n}, CP-SAT direkt {zf['cpsat_direkt']} von {n}, HiGHS umformuliert {zf['highs_umf']} von {n}; "
            f"g = F + 1: HiGHS direkt {z1['highs_direkt']} von {n}, CP-SAT direkt {z1['cpsat_direkt']} von {n}, HiGHS umformuliert {z1['highs_umf']} von {n}. "
            f"{_gebinde_fazit(zf, z1, n)} "
            "Die Frobenius-Zahl und die Frage „geht g?“ entscheidet außerdem das Restklassenverfahren ohne Gitter. Seine Zeit ist kein fairer Vergleich zur Umformulierung (andere Zähleinheit).")
    art = "success" if zf["highs_umf"] == n and zf["highs_direkt"] < n else "info"
    return art, text

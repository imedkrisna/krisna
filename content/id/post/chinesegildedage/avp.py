"""Added-variable plot: korupsi vs pertumbuhan, dikontrol log PDB per kapita PPP awal periode."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import statsmodels.api as sm
from matplotlib.patheffects import withStroke

AKHIR = 2024
OWID = "https://ourworldindata.org/grapher/{}.csv"
WDI = "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.PP.KD"
TINTA, ABU = "#191919", "#9c9c9c"
SOROT = {"CHN": ("Tiongkok", "red"), "IDN": ("Indonesia", "blue")}


def ambil_korupsi(slug, kolom):
    df = pd.read_csv(OWID.format(slug), storage_options={"User-Agent": "Mozilla/5.0"})
    return df.rename(columns={"Code": "iso3", kolom: "korupsi"}).dropna(subset=["iso3", "korupsi"])


def ambil_pdb():
    r = requests.get(WDI, params={"format": "json", "date": f"1990:{AKHIR}", "per_page": 30000}, timeout=90)
    r.raise_for_status()
    baris = [(x["countryiso3code"], int(x["date"]), x["value"]) for x in r.json()[1] if x["countryiso3code"]]
    return pd.DataFrame(baris, columns=["iso3", "tahun", "pdb"]).pivot(index="iso3", columns="tahun", values="pdb")


def residual(y, kontrol):
    """Residual y terhadap kontrol, digeser kembali ke rata-rata y."""
    return sm.OLS(y, sm.add_constant(kontrol)).fit().resid + y.mean()


def gambar(korupsi, pdb, awal, label, sumbu_x, berkas):
    """label: {iso3: (nama, geser_x, geser_y, ha)}"""
    df = korupsi[korupsi["Year"] == awal].set_index("iso3")[["korupsi"]].join(pd.DataFrame({
        "tumbuh": ((pdb[AKHIR] / pdb[awal]) ** (1 / (AKHIR - awal)) - 1) * 100,
        "log_pdb": np.log(pdb[awal]),
    })).dropna()
    model = sm.OLS(df["tumbuh"], sm.add_constant(df[["korupsi", "log_pdb"]])).fit(cov_type="HC1")
    b = model.params["korupsi"]
    x, y = residual(df["korupsi"], df["log_pdb"]), residual(df["tumbuh"], df["log_pdb"])

    fig, ax = plt.subplots(figsize=(8, 5.6))
    ax.scatter(x, y, s=34, color=ABU, alpha=0.55, lw=0)
    ujung = np.array([x.min(), x.max()])
    ax.plot(ujung, y.mean() + b * (ujung - x.mean()), color=TINTA, lw=1.5, ls="--")
    for iso3, (nama, dx, dy, ha) in label.items():
        warna = SOROT[iso3][1] if iso3 in SOROT else None
        ax.scatter(x[iso3], y[iso3], s=110 if warna else 40, color=warna or "#555555",
                   edgecolor="white", lw=1.5, zorder=5 if warna else 3)
        ax.annotate(nama, (x[iso3], y[iso3]), xytext=(dx, dy), textcoords="offset points", ha=ha,
                    fontsize=12 if warna else 10, fontweight="bold" if warna else "normal", color=TINTA,
                    path_effects=[withStroke(linewidth=3, foreground="white")], zorder=6)
    ax.set_xlabel(sumbu_x)
    ax.set_ylabel(f"Pertumbuhan PDB riil per kapita {awal}-{AKHIR},\ndisesuaikan (% per tahun)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(Path(__file__).parent / berkas, dpi=150)
    print(f"{berkas}: n={len(df)}, b={b:.3f}, se={model.bse['korupsi']:.3f}, p={model.pvalues['korupsi']:.3f}")


if __name__ == "__main__":
    pdb = ambil_pdb()
    gambar(ambil_korupsi("ti-corruption-perception-index", "Corruption Perceptions Index"), pdb, 2012,
           {"CHN": ("Tiongkok", 0, 10, "center"), "IDN": ("Indonesia", -9, -4, "right"),
            "GUY": ("Guyana", 8, -4, "left"), "IND": ("India", 7, 2, "left"), "RUS": ("Rusia", 0, 8, "center"),
            "USA": ("AS", 0, 8, "center"), "SGP": ("Singapura", 0, 8, "center"), "DNK": ("Denmark", 0, -16, "center")},
           "Skor CPI 2012, disesuaikan (makin ke kanan makin bersih)", "avp_cpi.png")
    gambar(ambil_korupsi("political-corruption-index", "Political Corruption Index"), pdb, 1990,
           {"CHN": ("Tiongkok", 10, -4, "left"), "IDN": ("Indonesia", 0, 10, "center"),
            "GUY": ("Guyana", 8, -4, "left"), "VNM": ("Vietnam", 8, -2, "left"), "IND": ("India", 7, -4, "left"),
            "SGP": ("Singapura", -7, -4, "right"), "KOR": ("Korea Selatan", 8, -4, "left"),
            "MYS": ("Malaysia", 7, -4, "left"), "RUS": ("Rusia", 0, -16, "center"), "DNK": ("Denmark", 0, -16, "center")},
           "Indeks korupsi V-Dem 1990, disesuaikan (makin ke kanan makin korup)", "avp_vdem.png")

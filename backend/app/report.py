"""Rapport A4 sans dépendance externe. Police PDF standard Helvetica, encodage WinAnsi."""
from textwrap import wrap
from fastapi import Response
from pydantic import Field
from .models import Model,Name


class Observation(Model):
    label: Name
    value: float
    unit: Name
    detail: str = Field(max_length=40000)
    us: float


class Report(Model):
    title: str = Field(max_length=200)
    rows: list[Observation] = Field(max_length=12)
    notes: list[str] = Field(max_length=12)
    links: list[str] = Field(max_length=400)
    built: list[str] = Field(default_factory=list, max_length=400)
    samples: int
    study: dict | None = None


def make_pdf(name: Name, result: Report):
    pages=[]
    def line(text,y,size=10,color="0.09 0.21 0.30",font="F1"):
        data=text.replace("→","->").replace("–","-").replace("\\","\\\\").replace("(","\\(").replace(")","\\)")
        pages[-1].append(f"BT /{font} {size} Tf {color} rg 44 {y} Td ({data}) Tj ET")
    def page():
        pages.append(["0.06 0.19 0.27 rg 0 763 595 79 re f"])
        line("SmartNetwork    /    Simulation",799,18,"1 1 1","F2")
        line(f"Master IASC     |     Optimisation et théorie des graphes     |     {len(pages)}",30,9)
        return 735
    y=page()
    def paragraph(text,size=10,heading=False):
        nonlocal y
        for part in wrap(text,width=int(730/size)):
            if y<65:
                y=page()
            line(part,y,size,"0 0.42 0.35" if heading else "0.09 0.21 0.30","F2" if heading else "F1")
            y-=size+6
        y-=4
    paragraph(name,16,True)
    paragraph(result.title,14)
    paragraph(f"Durées médianes sur {result.samples} essais par méthode, hors transmission HTTP.")
    for item in result.rows:
        if y<132:
            y=page()
        paragraph(f"{item.label}   |   {item.value:.8g} {item.unit}   |   {item.us:.2f} µs",12,True)
        paragraph(item.detail)
    paragraph("Interprétation",13,True)
    for note in result.notes:
        paragraph(note)
    objects=[b"<< /Type /Catalog /Pages 2 0 R >>",
             ("<< /Type /Pages /Count %d /Kids ["%len(pages)+" ".join(f"{5+2*i} 0 R" for i in range(len(pages)))+"] >>").encode()]
    for face in ("Helvetica","Helvetica-Bold"):
        objects.append(f"<< /Type /Font /Subtype /Type1 /BaseFont /{face} /Encoding /WinAnsiEncoding >>".encode())
    for i,parts in enumerate(pages):
        stream="\n".join(parts).encode("cp1252","replace")
        objects.extend([f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {6+i*2} 0 R >>".encode(),
                        b"<< /Length %d >>\nstream\n"%len(stream)+stream+b"\nendstream"])
    doc=bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets=[]
    for i,obj in enumerate(objects,1):
        offsets.append(len(doc))
        doc.extend(b"%d 0 obj\n"%i+obj+b"\nendobj\n")
    start=len(doc)
    doc.extend(b"xref\n0 %d\n0000000000 65535 f \n"%(len(objects)+1))
    for off in offsets:
        doc.extend(b"%010d 00000 n \n"%off)
    doc.extend(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n"%(len(objects)+1,start)+b"%%EOF\n")
    return Response(bytes(doc),media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=SmartNetwork.pdf"})

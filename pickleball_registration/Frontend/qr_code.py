import qrcode
from io import BytesIO

def generate_upi_qr(upi_id: str, name: str, amount: float):
    upi_url = f"upi://pay?pa={upi_id}&pn={name}&am={amount}&cu=INR"
    img = qrcode.make(upi_url)

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
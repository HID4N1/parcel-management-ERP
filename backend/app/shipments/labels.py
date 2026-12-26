import base64
import io

import barcode
from barcode.writer import SVGWriter
import qrcode


def label_snapshot(parcel):
    # Deliberately exclude identity numbers and evidence from labels.
    def person(snapshot):
        return {key: snapshot[key] for key in ('first_name', 'last_name', 'phone')}
    return {
        'tracking_number': parcel.tracking_number, 'sender': person(parcel.sender_snapshot),
        'recipient': person(parcel.recipient_snapshot), 'origin': parcel.origin_snapshot,
        'destination': parcel.destination_snapshot, 'description': parcel.description,
        'pricing_type': parcel.pricing_type, 'actual_weight': str(parcel.actual_weight) if parcel.actual_weight else None,
        'billable_weight': str(parcel.billable_weight) if parcel.billable_weight else None,
        'total': str(parcel.total), 'currency': parcel.currency, 'payment_state': 'Payé' if parcel.paid_at else 'Non payé',
        'delivery_mode': parcel.delivery_mode, 'delivery_address': parcel.delivery_address,
        'delivery_city': parcel.delivery_city, 'delivery_country': parcel.delivery_country, 'delivery_phone': parcel.delivery_phone,
    }


def label_codes(tracking):
    qr = qrcode.QRCode(box_size=8, border=4)
    qr.add_data(tracking)
    qr.make(fit=True)
    output = io.BytesIO()
    qr.make_image().save(output, format='PNG')
    code = barcode.get('code128', tracking, writer=SVGWriter())
    # 0.375 mm is exactly 3 dots at 203 dpi; the label prints the SVG at its natural size.
    svg = code.render({'module_width': .375, 'module_height': 15, 'quiet_zone': 4, 'font_size': 0, 'write_text': False})
    return {'qr_data': base64.b64encode(output.getvalue()).decode(), 'barcode_data': base64.b64encode(svg).decode()}

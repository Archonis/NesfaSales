


class Utils:
    pass

def get_shipping_code_by_method(method) -> str | None:
        match method:
            case 'flatrate:Boskone Memberships & Fees only--No shipping required':
                return "N/A"
            case 'mvusps:MEDIA':
                return "M13"
            case 'USPS Priority Mail':
                return "M30"
            case 'USPS Priority Mail International':
                return "M34"
            case 'FedEx Ground Collect':
                return "R07"
            case "UPS Ground Collect":
                return "CLL"
            case _:
                print(f"ERROR: Unknown shipping method {method}")
                return None
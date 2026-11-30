import tldextract

def extractor(url: str):
    extracted_url = tldextract.extract(url)
    dashed_fqdn = extracted_url.fqdn.replace(".", "-")
    return dashed_fqdn
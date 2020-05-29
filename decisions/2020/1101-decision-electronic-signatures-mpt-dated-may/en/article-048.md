Article 48 Defining the format of the electronic signature certificate, the revocation list
and the status of the electronic signature certificate (Certificate, CRL and OCSP
profiles)

The electronic signature certificate provider must specify the format of the electronic
signature certificate, cancellation signature and the status of the electronic signature
certificate as follows:
1.Certificate Profile must comply with ITU-T X.509 version 3 and standard of RFC 5280
Internet X.509 Public key infrastructure certificate and CRL at least.
1.1.Certificate extensions must comply with the standards of ITU-T X.509 and standards
of RFC 5280 at least and consist of documents as follows:
- Key usage must be specified in the electronic signature certificate, with at least a digital
signature, key Cert Sign and CRL Sign.
- CRL Distribution Points must specify which channels have access to the electronic
signature cancellation list.
- Authority key identifier must specify the identification information of the issuer of the
electronic signature on the electronic signature certificate.
- Subject key identifier must be specified in the electronic signature certificate.

1.2.Name Forms must specify the issuer and subject details such as country (C),
Organization (O) and Common Name (CN).
2.Certification Revocation List (CRL) Profile must provide information on the list of
revocation items such as Authority Key Identifier and Base CRL Number in
accordance with ITU-T X.509 version 2 and standards of RFC 5280 at least.
3.Online Certificate Status Protocol (OCSP) Profile must be able to verify the status of
the electronic signature certificate.

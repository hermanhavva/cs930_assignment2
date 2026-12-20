# References and scope

The local assignment is `../../CS930 APQC Task 2.pdf`, pages 1-2, 4-6. The experiment implements Profile A, Scenario 2.1 and its two bonus requests. The PDF's recommended sources [2], [4], and [7] were checked against their original publications:

1. [NIST FIPS 204, Module-Lattice-Based Digital Signature Standard](https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.204.pdf), Sections 3.3-3.4 and Algorithm 7. It explains why a response containing a secret-dependent shift needs rejection sampling, and why a commitment mask must not be reused.
2. [V. Lyubashevsky, Fiat-Shamir With Aborts (ASIACRYPT 2009)](https://iacr.org/archive/asiacrypt2009/59120596/59120596.pdf), the origin of the abort/rejection approach.
3. [CRYSTALS-Dilithium specification, version 3.1](https://pq-crystals.org/dilithium/data/dilithium-specification-round3-20210208.pdf), the precursor design underlying ML-DSA.

These sources motivate the experiment. The code follows the **assignment's toy formulas**, not the full parameter sets, polynomial ring, hints, hash challenge, or multiple rejection tests in FIPS 204.

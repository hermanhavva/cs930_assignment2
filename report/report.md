# Rejection sampling in a toy Fiat-Shamir signature

Task 2, Profile A, Scenario 2.1 | Herman Havva

## 1. Model and scope

This experiment implements the assignment's integer-vector teaching model, not ML-DSA. A public matrix A has size 16 x 8 over residues modulo q = 1009. The secret s has eight coordinates in [-3, 3]; each fresh mask y has coordinates in [-20, 20]. The public value and signing equations are:

$$t=As\ \mathrm{mod}\ q,\qquad w=Ay\ \mathrm{mod}\ q$$

$$c=H(w,\mu)\in\{-1,+1\},\qquad z=y+cs$$

Verification recomputes the challenge from A z - c t modulo q and checks the response bound. SHA-256 encodes the challenge; NumPy default_rng generates masks and keys.

## 2. Why the unprotected response leaks

On each signing attempt, NumPy default_rng draws a fresh eight-coordinate mask y. Each coordinate is sampled independently and uniformly from the integers -20 through 20 (the upper endpoint is included). The recorded run seed makes this sequence reproducible. The challenge c is computed from the message and w by hashing; it is not drawn independently.

Since c is +1 or -1, multiplying the response by c leaves the secret as a fixed offset (c squared is 1):

$$cz=cy+s$$

For example, a secret coordinate of 2, mask coordinate of 5, and challenge of -1 produce a response coordinate of 3 and a signed response of -3.

If the hash signs behave like random signs, c y stays roughly centered around zero. Averaging many signed responses therefore approaches s. Their coordinatewise minimum and maximum approach s - 20 and s + 20, so their midpoint also approaches s. This random-sign approximation motivates the estimators; the experiment measures how well they work.

$$\hat{s}_{\mathrm{mean}}=\mathrm{round}\!\left(\frac{1}{K}\sum_{i=1}^{K}c_i z_i\right)$$

$$\hat{s}_{\mathrm{mid},j}=\mathrm{round}\!\left(\frac{\min_i(c_i z_{i,j})+\max_i(c_i z_{i,j})}{2}\right)$$

Rounding uses ties-to-even.

We compare two signing modes. Without rejection, we keep the first response. With rejection (the protected run), we discard a response if any coordinate exceeds 17 in absolute value, then draw a fresh mask for the same message. Only an accepted response is released. The accepted interval [-17, 17] fits inside the possible mask interval for every secret coordinate. In the idealized independent-challenge model, each coordinate has 35 accepted values out of 41 mask values. Accepted signed responses also lie in [-17, 17], with their extremes centered near zero rather than s.

$$\Pr[\mathrm{accept}]=\left(\frac{35}{41}\right)^8\approx 28.20\%$$

## 3. Method

For each of {{seed_count}} seeds (0 to {{last_seed}}), we generated one key and 3,000 signatures on distinct messages without rejection. The six K values use nested prefixes of each run. We separately generated {{accepted_count}} accepted signatures with fixed seed {{rejection_seed}}. Raw summaries, parameters, and exact seeds are saved in results/experiment.json.

<!-- pagebreak -->

## 4. Attack without rejection

![Secret-coordinate recovery](../results/recovery.png)

Figure 1. Horizontal axis (log scale): signatures K collected for each key. Vertical axis: correct secret coordinates divided by eight, averaged over {{seed_count}} keys. Blue is the sample mean; orange is the midpoint. Both use the same unprotected signatures. A higher line means more secret coordinates were recovered, not a higher whole-key success rate.

{{results_table}}

At K = 500, the orange midpoint line reaches {{midpoint_500}} of coordinates on average, versus {{mean_500}} for the blue mean line. The midpoint recovered all eight coordinates for {{full_key_count_500}} of {{seed_count}} keys. It is faster here because extreme values of a bounded mask appear after relatively few samples. The sample mean retains random-mask noise that falls roughly with the inverse square root of K.

<!-- pagebreak -->

## 5. Rejection sampling and mask reuse

![Signed-response histograms](../results/histograms.png)

Figure 2. One coordinate (j = {{histogram_coordinate}}) of signed response c z, where the true secret coordinate is {{histogram_secret}}. Horizontal axis: its integer value. Vertical axis: how many of {{accepted_count}} signatures have that value. Both panels use the same key but different messages and masks. Left: first response kept; values are shifted by the secret. Right: only responses passing rejection; values are centered at zero.

### Reading the protected run

For one fixed key, we requested {{accepted_count}} accepted signatures. Signing took {{attempts}} attempts in total, counting discarded responses: {{empirical_acceptance}} were accepted, close to the {{theoretical_acceptance}} prediction. On those accepted signatures, the sample mean guessed {{mean_estimate}} and the midpoint guessed {{midpoint_estimate}}, whereas the true secret was {{secret}}. Both attacks failed on this fixed seed; the experiment ran as intended. This observation does not establish failure for every key.

### Bonus: repeating a mask

If the same y is used twice with different challenges, subtracting the responses cancels the mask:

$$z_1-z_2=(c_1-c_2)s,\qquad s=\frac{z_1-z_2}{c_1-c_2}$$

Seed {{reuse_seed}} found two opposite-challenge signatures after {{mask_trials}} mask candidates. Both met the protected response bound, and the recovered vector equaled {{recovered_secret}}. Rejection alone does not repair mask reuse.

<!-- pagebreak -->

## 6. Validation and interpretation

### Checks

Automated tests cover key and verification equations, response bounds, altered messages with opposite hash challenges, invalid shapes and masks, estimator arithmetic, deterministic reruns, the 5,000-accepted-signature result, and exact recovery from a reused mask. The saved run used {{seed_count}} seeds; all tests and Ruff checks passed. The README gives the exact commands.

### Limits of this teaching model

The public key equation above has no error term. With a full-rank A, ordinary linear algebra modulo q can recover s directly, regardless of rejection sampling. Also, a one-bit challenge gives weak message binding: an altered message can produce the same challenge with about 1/2 probability. These simplifications are specified by the assignment; the measured protection concerns only the two signature-based estimators. ML-DSA uses polynomial modules, a much larger challenge space, and further checks. This experiment makes no claim about breaking or validating a production ML-DSA implementation.

## 7. Sources

[1] CS930 APQC Task 2, Profile A, Scenario 2.1, course assignment (2026).  
[2] NIST, FIPS 204, Sections 3.3-3.4 and Algorithm 7 (2024): https://doi.org/10.6028/NIST.FIPS.204  
[3] V. Lyubashevsky, Fiat-Shamir With Aborts, ASIACRYPT (2009): https://doi.org/10.1007/978-3-642-10366-7_35  
[4] CRYSTALS-Dilithium specification, version 3.1 (2021): https://pq-crystals.org/dilithium/data/dilithium-specification-round3-20210208.pdf

## 8. AI use and manual verification

Model: OpenAI GPT-6 (Codex), December 2026. AI assisted with Python code, tests, plots, and report drafting. We corrected an initial test that assumed every changed message would fail verification; the one-bit challenge makes that false. We checked the formulas against the assignment and FIPS 204, reran the fixed-seed experiment, inspected the plots, and ran the documented tests and linter. Student verification and the narrated video are still pending; those steps should be completed before submission.

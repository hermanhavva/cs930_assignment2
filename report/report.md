# Rejection sampling in a toy Fiat-Shamir signature

Task 2, Profile A, Scenario 2.1 | Herman Havva

Video defence: [https://youtu.be/chMI-CaZAho](https://youtu.be/chMI-CaZAho)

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

Rounding uses ties-to-even (`np.rint`).

We compare two signing modes. Without rejection, we keep the first response. With rejection (the protected run), we discard a response if any coordinate exceeds 17 in absolute value, then draw a fresh mask for the same message. Only an accepted response is released. The accepted interval [-17, 17] fits inside the possible mask interval for every secret coordinate. In the idealized independent-challenge model, each coordinate has 35 accepted values out of 41 mask values. Accepted signed responses also lie in [-17, 17], with their extremes centered near zero rather than s.

$$\Pr[\mathrm{accept}]=\left(\frac{35}{41}\right)^8\approx 28.20\%$$

## 3. Method

For each of {{seed_count}} seeds (0 to {{last_seed}}), we generated one key and used it in both modes. Each mode signs the same 3,000 distinct messages with its own mask stream; the protected mode retries until each signature passes the bound. The six K values use nested prefixes of released signatures. We also ran a separate {{accepted_count}}-signature histogram example with seed {{rejection_seed}}. Parameters, estimates, attempts, and seeds are saved in results/experiment.json.

<!-- pagebreak -->

## 4. Recovery with and without rejection

![Secret-coordinate recovery](../results/recovery.png)

Figure 1. Each panel uses the same {{seed_count}} keys and K released signatures per key (horizontal log scale). The vertical axis is the mean fraction of eight secret coordinates guessed correctly. Blue is the sample mean; orange is the midpoint. The gray dashed line is the {{zero_baseline}} score from always guessing zero, because some true coordinates are zero. The panels share a vertical scale; the plotted fraction is not whole-key success.

{{results_table}}

At K = 3,000, unprotected mean and midpoint recover {{mean_3000}} and {{midpoint_3000}} of coordinates; protected mean and midpoint recover {{protected_mean_3000}} and {{protected_midpoint_3000}}, both near the zero-guess baseline. Whole-key recovery at this K is {{mean_whole_keys_3000}}/{{seed_count}} and {{midpoint_whole_keys_3000}}/{{seed_count}} without rejection, versus {{protected_mean_whole_keys_3000}}/{{seed_count}} and {{protected_midpoint_whole_keys_3000}}/{{seed_count}} with rejection. The protected campaign required {{protected_campaign_attempts}} attempts for {{protected_campaign_accepted}} accepted signatures ({{protected_campaign_rate}} accepted). These results concern only the two tested estimators.

<!-- pagebreak -->

## 5. Rejection sampling and mask reuse

![Illustrative rejection interval](../docs/rejection_window.png)

Figure 2. Illustration of the rejection window: green points fall inside the accepted interval; red points fall outside it. The image uses a mask range of [-10, 10] and an acceptance window of [-7, 7] for illustration. Our experiment instead uses [-20, 20] and [-17, 17].

![Signed-response histograms](../results/histograms.png)

Figure 3. One coordinate (j = {{histogram_coordinate}}) of signed response c z, where the true secret coordinate is {{histogram_secret}}. Horizontal axis: its integer value. Vertical axis: how many of {{accepted_count}} signatures have that value. Both panels use the same key but different messages and masks. Left: first response kept; values are shifted by the secret. Right: only responses passing rejection; values are centered at zero.

### Reading the protected run

For one fixed key, we requested {{accepted_count}} accepted signatures. Signing took {{attempts}} attempts in total, counting discarded responses: {{empirical_acceptance}} were accepted, close to the {{theoretical_acceptance}} prediction. On those accepted signatures, the sample mean guessed {{mean_estimate}} and the midpoint guessed {{midpoint_estimate}}, whereas the true secret was {{secret}}. This one-key histogram illustrates the separate {{seed_count}}-key comparison in Figure 1.

### Bonus: repeating a mask

The signer should draw a new mask for every message. Here we deliberately sign two fixed messages using the same mask y. Their commitment w is identical, but hashing each message can give different challenges. The observer sees the two challenges and responses; the mask itself is not needed.

$$z_1=y+c_1s,\qquad z_2=y+c_2s$$

Subtracting cancels y. When the challenges differ, their difference is +2 or -2, so division recovers each secret coordinate exactly:

$$z_1-z_2=(c_1-c_2)s,\qquad s=\frac{z_1-z_2}{c_1-c_2}$$

Seed {{reuse_seed}} fixes the generated key and sequence of candidate masks; it is only for reproducibility. After {{mask_trials}} candidates, the two fixed messages produced different challenges while both responses met the protected bound. Their recovered secret was {{recovered_secret}}. The validator replays the pair and verifies both signatures. Rejection alone does not repair mask reuse.

<!-- pagebreak -->

## 6. Validation and interpretation

### Checks

From the repository root, run these commands with Python >=3.11:

```sh
uv sync --locked --extra dev
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
run_dir="results/runs/$(date -u +%Y%m%dT%H%M%S)-$$"
uv run toy-dsa --seed-count 100 --output "$run_dir"
uv run python scripts/validate_results.py "$run_dir/experiment.json"
```
Expected output: 
```
9 passed in 2.50s
All checks passed!
14 files already formatted
Saved experiment data and plots to results/runs/20261220T170952-3283
Accepted 5000 of 17718 attempts
Protected campaign: 300000 accepted in 1064814 attempts
Unprotected whole-vector recovery at K=3,000 (mean): 86/100 (86.0%)
Unprotected whole-vector recovery at K=3,000 (midpoint): 100/100 (100.0%)
Protected whole-vector recovery at K=3,000 (mean): 0/100 (0.0%)
Protected whole-vector recovery at K=3,000 (midpoint): 0/100 (0.0%)
Fixed-seed protected histogram run estimates: mean=[0, 0, 0, 0, 0, 0, 0, 0], midpoint=[0, 0, 0, 0, 0, 0, 0, 0]
Validated 100 paired keys, 6 K values, 300,000 protected signatures in 1,064,814 attempts, and mask-reuse replay.
```

The first command installs locked dependencies. Pytest checks signing, verification, estimator arithmetic, fixed seeds, and mask reuse; Ruff checks code style. The experiment command writes a fresh timestamped folder and refuses an existing output directory. The validator checks paired keys, recovery counts, attempt totals, histogram totals, and acceptance rates, then replays the reused-mask pair and verifies both signatures. It should report {{seed_count}} keys, six K values, and {{protected_campaign_accepted}} protected signatures in {{protected_campaign_attempts}} attempts. The report stays linked to the archived files directly under results/. Wall-clock runtime can vary.

### Limits of this teaching model

The public key equation above has no error term. With a full-rank A, ordinary linear algebra modulo q can recover s directly, regardless of rejection sampling. Also, a one-bit challenge gives weak message binding: an altered message can produce the same challenge with about 1/2 probability. These simplifications are specified by the assignment; the measured protection concerns only the two signature-based estimators. ML-DSA uses polynomial modules, a much larger challenge space, and further checks. This experiment makes no claim about breaking or validating a production ML-DSA implementation.

## 7. AI use and manual verification

Model: OpenAI GPT-6-Sol (Codex), December 2026. AI assisted with Python code, tests, plots, and report drafting. The ownership 
of the artifacts ~98% belongs to AI.

## 8. Sources

[1] CS930 APQC Task 2, Profile A, Scenario 2.1, course assignment (2026).  
[2] NIST, FIPS 204, Sections 3.3-3.4 and Algorithm 7 (2024): https://doi.org/10.6028/NIST.FIPS.204  
[3] V. Lyubashevsky, Fiat-Shamir With Aborts, ASIACRYPT (2009): https://doi.org/10.1007/978-3-642-10366-7_35  
[4] CRYSTALS-Dilithium specification, version 3.1 (2021): https://pq-crystals.org/dilithium/data/dilithium-specification-round3-20210208.pdf

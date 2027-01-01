# How we curated PMC-PaIR 2.0.0 after annotation

[Zenodo 2.0.0](https://doi.org/10.5281/zenodo.25449144) and the [Hugging Face dataset](https://huggingface.co/datasets/dhtandguy21/PMC-PaIR) share one set of positive pairs, files and article-disjoint partitions. Use these files together. The [construction method](METHOD.md) explains how pair annotations were obtained. This account explains how we decided which annotations and source material to include in this edition.

[Version 2.0.1](https://doi.org/10.5281/zenodo.25866593) retains this population and its original split. Its licence and reuse instructions were clarified. Use the [new inventory](DEPOSIT.md#edition-checks) for this edition. The account below describes the selection made for version 2.0.0.

## From historical annotations to complete pairs

The [original edition](https://doi.org/10.5281/zenodo.23439169) recorded 86,144 positive pairs involving 86,893 image IDs. It distributed 86,825 image and caption sets. The 68 missing sets affected 116 pairs. Restricting the original annotations to pairs with both endpoints available gives 86,028 pairs involving 86,779 images. Another 46 distributed images had no partner in that subset.

We reviewed the full annotation list, including links to originally withheld files. We kept each surviving row in its original order with its original `pair_id`, `modality`, `anatomy` and `diagnosis` values. We treated the two endpoints as an unordered pair for duplicate detection. After each selection we counted the distinct endpoints of surviving pairs. A file can meet redistribution criteria and still disappear when its last partner is removed.

| Selection from the historical annotations | Positive pairs | Images with a partner |
|---|---:|---:|
| All annotated relationships | 86,144 | 86,893 |
| After file and required descriptor checks | 85,864 | 86,661 |
| After checking distinct source articles and citation support | 85,839 | 86,637 |
| After removing training copies and one suspected repeated case | 85,830 | 86,624 |
| After a final redistribution decision, version 2.0.0 | **85,828** | **86,623** |

### File eligibility and credits

We reassessed the 68 originally withheld sets and 158 additional sets distributed in the original edition. We checked the applicable article grants, figure and caption credits, exceptions and evidence of material from other sources. We retained 3 of the first group and 92 of the second. Compared with withholding all 226 sets under the same descriptor checks, those 95 decisions restored 176 positive pairs and gave 50 other images a partner again. All 176 pairs survived subsequent checks. Only the three previously withheld sets required adding source files absent from the original download.

Of the other 131 sets, 46 had NoDerivatives terms incompatible with our release criteria and one remained excluded for privacy. For 84 sets we could not establish sufficient evidence of redistribution rights. The principal problems were conflicting evidence for 43, third-party rights for 36 and missing grants for five. A later, separate decision concerned one more test image. Both articles showing the shared view indicated CC BY 4.0, but authority to redistribute that view remained uncertain. We omitted it and its two pairs as a precaution. Both partners retained other links.

In the version 2.0.0 attribution tables we corrected licence information for 79 retained sets, including 38 missing noncommercial conditions. Those corrections concern credits and terms for retained material. They do not count as pair exclusions. We preserved 23 explicit CC BY-NC grants without assigning an undocumented version. Consult `attribution.csv` and `attribution_articles.csv` alongside `contribution_credits.csv`, `descriptor_credits.csv` and the dataset's `LICENSE.md`. The collection licence covers the compilers’ rights. Individual sources have their own terms.

## Counting exclusions once

We assigned each excluded row one primary reason, counting file exclusions first. Of 16 pairs with insufficient support for the diagnosis description, three also had an incompatible file. Only 13 therefore added a separate exclusion. A fourth overlapping row had incompatible files at both endpoints. In total, 312 excluded rows had one recorded cause and four had two.

| Primary reason for excluding a pair | Training | Validation | Test | Total |
|---|---:|---:|---:|---:|
| Incompatible source terms | 68 | 0 | 4 | 72 |
| Unresolved redistribution evidence in the two file groups | 172 | 14 | 7 | 193 |
| Privacy exclusion | 2 | 0 | 0 | 2 |
| Unsupported diagnosis description with eligible files | 13 | 0 | 0 | 13 |
| Both endpoints from the same article | 12 | 0 | 7 | 19 |
| Unresolved training citations | 5 | 0 | 0 | 5 |
| Unsupported disputed test citation | 0 | 0 | 1 | 1 |
| Confirmed cross-partition image reuse | 7 | 0 | 0 | 7 |
| Suspected repeated case | 2 | 0 | 0 | 2 |
| Final redistribution precaution | 0 | 0 | 2 | 2 |
| **Total** | **281** | **14** | **21** | **316** |

The first three rows account for 267 pairs, 113 from the original withholding group and 154 from the additional group. At image level, 270 historical IDs fall outside this edition. They comprise 132 file exclusions including the final precaution, seven deliberately removed training images and 131 other images left without a partner. Of those 131, 101 lost their last link at the file and descriptor checks, 24 at the article and citation checks and six during the reuse review.

## Image reuse across partitions

Different articles can show the same image. We compared file hashes and decoded pixels across all three partition boundaries. We also screened whole images and regions using perceptual hashes, reflections, normalized correlation and geometrically verified local features. Visual review of selected candidates distinguished shared panels and crops from similar anatomy or layout.

Training and validation shared two exact copies and two further instances of shared content. Training and test shared two instances of reused content. We found no confirmed validation–test match. Removing the six training copies dropped seven pairs. We removed one additional training image and its two links because it appeared to show a repeated case, although we could not confirm this. The separate redistribution decision above concerned one of the two test counterparts.

In the final files, no identical JPEG or equal decoded image crossed partitions. All 47 groups of images with identical decoded pixels were within partitions. No confirmed cross-partition reuse remained among the reviewed candidates. Screening cannot rule out undetected panel reuse or repeated patients.

## Fixed partitions and updated labels

We kept each surviving image's historical assignment. We did not repartition the reduced graph. Every pair joins distinct articles in one partition, each article occurs in just one partition and every released image has a positive partner.

| Partition | Pairs | Images and captions | Articles | Label assignments |
|---|---:|---:|---:|---:|
| Training | 69,981 | 70,312 | 45,199 | 257,699 |
| Validation | 8,020 | 8,233 | 5,418 | 29,776 |
| Test | 7,827 | 8,078 | 5,245 | 29,503 |
| **Total** | **85,828** | **86,623** | **55,862** | **316,978** |

We rebuilt image-level labels from the retained descriptions using the [label rules](LABEL_RULES.md). Each field contains the union of supported categories. The caption rule supplied evidence for `nuclear_medicine` in 2,799 images. A field receives `other` only when no specific category remains. Reconstruct query text from surviving pairs as well. The annotations describe shared features and should not be used as clinical diagnoses.

All 8,078 test images enter the query and gallery lists before per-query masking. Direct partners are positives. Exclude the query itself and ignore indirect-only members of its connected component. Four excluded relationships still have two retained training endpoints. When training on 2.0.0 or 2.0.1, exclude those four relationships from negative sampling in both directions. This safeguard leaves evaluation membership unchanged.

## Reference-only citation records

Several image pairs can refer to the same two cases. To join a pair to `case_pairs.csv`, convert each image ID's first two components to `article-case`, sort the two case strings and join them with `|`. Use `case_a_uid` and `case_b_uid` for original annotation roles and `citing_pmcid` and `cited_pmcid` for citation direction. Neither sorted keys nor pair order establish who cited whom.

Of 48,186 case records, 47,828 link to `case_pair_references.csv`, covering 31,992 distinct citing articles. The other 358 had no original extracted passage record and carry `has_reference=0`. We corrected 104 citation directions and 92 other bibliography entries. The 196 populated `reference_id` values identify bibliography entries. They do not locate passages. We left 86 ambiguous passage locations unresolved. The download omits copied citation passages and intermediate questions and answers.

We separately reviewed 13 pairs for which the original passage was unreliable. The corrected references linked distinct reports, and the figures, captions and case evidence supported the retained descriptions. These 11 training and two validation pairs are distinct from the 13 exclusions for unsupported diagnoses. This targeted review does not establish the clinical accuracy of every annotation.

## What can be reproduced from the download

Follow the [deposit verification instructions](DEPOSIT.md) to check the 19 files, the 173,246 archive members, pair membership, assignments, labels and credit joins. The public files support rebuilding the released graph and checking its internal consistency without reapplying exclusions. Reconstructing the historical review would also require the original source evidence and item-level decisions. The aggregate counts above explain those decisions without distributing excluded material.

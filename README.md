# Child Privacy AI — open research baseline by Maven

**Status: early research baseline, not a trained child-specific AI model or a production anonymizer.** This independent repository contains newly written, local proof-of-concept code and synthetic tests. It is separate from the existing commercial MavenDoc platform. The proposed R&D will train and validate open models for detection of personal identifiers in child-related contexts and face localization in material involving children.

## Goal

Public-interest organizations frequently need to share documents and images without exposing children's identities. This project explores lightweight, locally deployable detection models and review interfaces that do not depend on proprietary cloud inference APIs. It does not perform identity recognition, facial age estimation, biometric matching, or automated decisions about children. Context must be supplied by a responsible operator or explicitly present in a document.

## Run the current baseline

Python 3.10+; the text example and unit tests require only the standard library.

```sh
python child_privacy.py text examples/synthetic_record.txt --output /tmp/child-review.txt
python -m unittest discover -s tests -v
```

The current baseline detects a deliberately narrow set of fields in explicitly marked English/Portuguese child record sections. It does not reliably detect identifiers in arbitrary real-world documents, and cannot determine whose data is present solely from a name. It returns character spans and a mandatory human-review status. The CLI writes a review draft, not a publication-ready anonymized file. No external calls, telemetry, or private user data are required.

### Image review draft (optional)

```sh
python -m pip install -r requirements-image.txt
python child_privacy.py image INPUT.png --child-context confirmed --boxes '[[10,20,40,50]]' --output /tmp/child-review.png
```

Boxes are reviewer-confirmed coordinates `[x,y,width,height]` from an image involving children. Use an upright, single-frame input. The preview writes a fresh PNG without copying source metadata. An optional local OpenCV frontal-face detector adapter is provided with `--detect-faces`; its results are generic face proposals, never child/age classifications. It requires a manually confirmed child-related context and human verification. The optional detector adapter has not yet been run in the baseline test environment. A detector may miss faces, and a blank result is not a safety certification.

## Research proposed (not implemented yet)

- Develop a contextual text model on synthetic and appropriately licensed data, compare against the existing production workflow, and measure sensitive-span precision/recall with held-out annotated fixtures.
- Evaluate local generic face detection and localization methods for safe visual redaction in child-related material. Do not infer age or identity from appearance.
- Publish properly licensed weights, model cards, local inference interfaces, reproducible evaluation and documentation; do not publish customer documents, biometric templates, or personal data.
- Validate with qualified reviewers and public-interest partners; assess missed identifiers, unnecessary redactions, cost, robustness and re-identification risks, and publish only aggregate metrics.
- Keep the commercial MavenDoc platform and its proprietary integrations outside this repository. Any future model must work independently of MavenDoc SaaS.

## Evidence and limitations

This repository is a new and limited baseline, not code extracted from the commercial platform. The existing MavenDoc workflow is demonstrated in this [public product video](https://www.youtube.com/watch?v=zO6P3SQjeL8). Its present capabilities and historical deployments should not be confused with results of this new open research model. All fixtures in this repository are fictitious; synthetic test results are not clinical, legal, operational or real-user validation.

## Privacy and responsible use

Use only locally authorized inputs, do not upload children's records to this repository or public issue trackers, and preserve strict access control and review. A data subject may be identifiable through surrounding context even when direct identifiers are removed. The tool is not a guarantee of anonymity, protection compliance or safe release. See [SECURITY.md](SECURITY.md).

Code license: MIT. Future models and data artifacts will require separate rights and licensing review before release.

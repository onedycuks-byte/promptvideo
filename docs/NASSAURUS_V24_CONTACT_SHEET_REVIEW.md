# Nassaurus v24 Contact-Sheet Review

## Purpose

The full-engine workflow now creates a JPEG contact sheet alongside the rendered MP4. It samples one frame per second by default and lays the frames out in a 3 × 3 grid. This makes visual review faster and gives reviewers a stable artifact to discuss.

## Run locally

```bash
python nassaurus/qa/contact_sheet.py input.mp4 artifacts/contact-sheet.jpg \
  --fps 1 --columns 3 --rows 3
```

FFmpeg must be installed. Thumbnail cells default to 270 × 480 pixels, preserving the portrait canvas. The sheet is a review aid, not an automated artistic-quality score.

## What reviewers should inspect

- Character visibility: no unintended cropping at the head, hands, feet, or props.
- Scale continuity: character size should not jump without a story reason.
- Framing: the subject should remain in the intended safe area.
- Scene continuity: camera changes and transitions should not create accidental jumps.
- Text safety: subtitles and titles must remain readable and clear of platform UI zones.
- Render integrity: inspect the MP4 itself as well as the contact sheet; a contact sheet cannot show motion quality.

## Safety boundary

This workflow runs only on the isolated integration branch. It does not publish to Facebook, does not alter the scheduled production workflow, and does not replace human review. The legacy renderer remains the production default until the full engine passes technical tests and visual acceptance.

# Manual Dataset Download Links

## Mozilla Common Voice (Multi-language)
**Website:** https://commonvoice.mozilla.org/en/datasets

**Steps:**
1. Go to the website
2. Accept their Terms of Service
3. Download these datasets:
   - **Hindi** (hi) - ~2-3 GB
   - **Tamil** (ta) - ~500 MB
   - **Telugu** (te) - ~300 MB
   - **English** (en) - ~100+ GB (full) or download delta segments

**After download:**
- Save files to: `C:\Users\Navinkumar\Downloads\ALM\dataset_creation\multilang_corpus\`
- Files will be named like: `cv-corpus-17.0-2024-03-15-hi.tar.gz`

---

## LibriSpeech (English)
**Website:** https://www.openslr.org/12/

**Recommended downloads:**
1. **dev-clean.tar.gz** (337 MB) - Clean dev set
   - Direct link: https://www.openslr.org/resources/12/dev-clean.tar.gz
   
2. **test-clean.tar.gz** (346 MB) - Clean test set
   - Direct link: https://www.openslr.org/resources/12/test-clean.tar.gz

3. **train-clean-100.tar.gz** (6.3 GB) - 100 hours of clean training data
   - Direct link: https://www.openslr.org/resources/12/train-clean-100.tar.gz

**After download:**
- Save to: `C:\Users\Navinkumar\Downloads\ALM\dataset_creation\multilang_corpus\`

---

## OpenSLR Indian Languages
**Main website:** https://www.openslr.org/

### Hindi
- **NPTEL Hindi Lectures** (Resource 64): https://www.openslr.org/64/
  - Download: https://www.openslr.org/resources/64/hindi.tar.gz (1 GB)

### Tamil
- **IIT Madras Tamil TTS** (Resource 65): https://www.openslr.org/65/
  - Download: https://www.openslr.org/resources/65/ta_in_male.zip (203 MB)

### Telugu
- **Telugu ASR** (Resource 66): https://www.openslr.org/66/
  - Download: https://www.openslr.org/resources/66/te_in_female.zip (37 MB)

### Kannada
- **Kannada ASR** (Resource 126): https://www.openslr.org/126/
  - Download: https://www.openslr.org/resources/126/kn_in_female.zip (84 MB)

### Bengali
- **Bengali ASR** (Resource 37): https://www.openslr.org/37/
  - Download: https://www.openslr.org/resources/37/asr_bengali.zip (278 bytes - seems broken)

---

## Google FLEURS (102 Languages)
**HuggingFace:** https://huggingface.co/datasets/google/fleurs

**Steps:**
1. Go to the dataset page
2. Click "Files and versions"
3. Download the languages you need:
   - `hi_in` (Hindi)
   - `ta_in` (Tamil)
   - `te_in` (Telugu)
   - `en_us` (English)

**Alternative:** Use HuggingFace CLI (if you have account):
```bash
huggingface-cli download google/fleurs --repo-type dataset
```

---

## VoxPopuli (Multilingual European Parliament)
**HuggingFace:** https://huggingface.co/datasets/facebook/voxpopuli

Contains English and European languages with transcripts.

---

## After Manual Download

1. **Create directory:**
```powershell
New-Item -ItemType Directory -Force -Path "C:\Users\Navinkumar\Downloads\ALM\dataset_creation\multilang_corpus"
```

2. **Move downloaded files:**
- Move all `.tar.gz`, `.zip` files to `multilang_corpus\` folder

3. **Extract with Python:**
```powershell
cd C:\Users\Navinkumar\Downloads\ALM\dataset_creation
python extract_manual_downloads.py
```

---

## Recommended Download Priority (Smallest → Largest)

1. ✅ **Telugu** (37 MB) - OpenSLR 66
2. ✅ **Tamil** (203 MB) - OpenSLR 65
3. ✅ **LibriSpeech dev-clean** (337 MB) - English
4. ✅ **Hindi** (1 GB) - OpenSLR 64
5. ⏳ **Common Voice Hindi** (2-3 GB) - If OpenSLR not enough
6. ⏳ **LibriSpeech train-clean-100** (6.3 GB) - More English data

Start with the smallest ones and test if they work before downloading huge files!

---

## Browser Download Tips

- Use **Chrome** or **Edge** with download manager
- Enable "Ask where to save each file" in browser settings
- Use **Internet Download Manager (IDM)** or **Free Download Manager** for resume support
- If download fails, right-click link → "Save link as..."

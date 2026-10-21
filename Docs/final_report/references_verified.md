# Signal-IQ final report: verified references

Checked 2026-10-18 and 2026-10-19 (web-page access date to print: **2026-10-19**, as requested; the checking itself ran on 18 Oct). Method: Crossref API (DOI metadata), arXiv API, PyPI JSON, JMLR/ACM/IEEE DOI resolution, TRID records, Open Library catalogue, and the publisher or agency pages named in the table. Where a page could not be fetched (HTTP 403/404) it is said so. Nothing below comes from memory alone.

Legend for "Verified?": **yes** = title, authors, venue and year matched a primary or catalogue record that I opened; **partly** = the work exists but one detail (volume, pages, original source of a figure) is unconfirmed; **no** = dropped.

---

## 1. Verification table

| Key | Short cite | Verified? | What was checked and where | Notes |
|---|---|---|---|---|
| Sims80 | Sims and Dobinson, SCAT, IEEE Trans. Veh. Technol., 1980 | yes | Crossref DOI 10.1109/T-VT.1980.23833 (authors, vol 29, no 2, pp 130-137, May 1980); TRID record 166937 (same pages; abstract mentions 35-39% peak journey-time gain over optimised fixed-time in an initial trial) | First author is **A. G. Sims** (TRID prints "Sim", a typo). Cite as vol. 29, not "VT-2". |
| SCATS_NSW | Transport for NSW, SCATS "About us" | yes | scats.nsw.gov.au/organisation/about-us opened: owner Transport for NSW; developed 1975 by NSW Dept of Main Roads; "over 63,000 intersections, 216 cities, 32 countries" | Counts differ between TfNSW pages (60,000/30 countries in a 2022 brochure that returned 403 to me). Quote the About-us page figure and its access date. The page does not explain detectors. |
| TfNSW_TSO | TfNSW, Traffic Signal Operation, TS 05493, 18 Nov 2024 | yes (with a warning) | PDF read in full text: p. 9 says a communications line links each controller to a SCATS regional computer (up to 250 sets of signals per computer); the detector section says inductive loops have proved the most reliable detector in NSW and that newer video/radar types have "potential for future use" | Every page carries a "SUPERSEDED" stamp, so check the current edition before citing. Used only for the loop-dependence limitation. |
| Hunt82 | Hunt, Robertson, Bretherton, Royle, SCOOT, Traffic Eng. Control, 1982 | yes | TRID record 186640 opened: authors P. B. Hunt, D. I. Robertson, R. D. Bretherton, M. C. Royle; vol 23, issue 4, Apr 1982, pp 190-192; abstract: about 12% delay reduction vs up-to-date fixed-time plans in Glasgow and Coventry trials | Candidate list was right on authors and year. Added vol/issue/pages. No DOI exists that I could find. A separate 1982 conference paper has a different author list (Bowen instead of Royle); do not mix them up. |
| TRL_SCOOT | TRL Software, SCOOT product page | yes | trlsoftware.com/products/traffic-control/scoot/ opened: product description, "typical delay reductions of 15%", used in over 350 towns and cities, current version "SCOOT 8AI" | Vendor marketing, so label the 15% as a vendor claim. Siemens page not used (not found). |
| TRL_SCOOT_Hist | TRL Software, SCOOT version history | yes | Page opened: v7.0 (2020) lists "loop failure logic to reduce detection requirements"; v4.0 lets SCOOT use stop-line loops when standard detector positions are impossible | Good evidence that detection layout is a known dependency. |
| Webster58 | Webster, Traffic Signal Settings, RRTP 39, 1958 | yes | Open Library catalogue (work OL193371W): two edition records, "Traffic signal settings", H.M.S.O., London, 1958, series "Road research technical paper no. 39", 44 or 45 pp | No publisher/TRL page online. Page count differs between records (44 vs 45), so leave pages out. Use "Road Research Technical Paper No. 39". |
| Smith13 | Smith, Barlow, Xie, Rubinstein, SURTRAC, TRB 2013 | yes | CMU Robotics Institute PDF read in full text: title, four authors, header "TRB 2013 Annual Meeting, paper revised from original submittal", abstract, detector section, results | No DOI. A different paper by the same four authors ("Smart Urban Signal Networks...", ICAPS 2013, DOI 10.1609/icaps.v23i1.13594) exists; do not conflate. |
| Abdulhai03 | Abdulhai, Pringle, Karakoulas, J. Transp. Eng., 2003 | yes | Crossref DOI 10.1061/(ASCE)0733-947X(2003)129:3(278): vol 129, no 3, pp 278-285, May 2003 | Candidate list was right. |
| ElTantawy13 | El-Tantawy, Abdulhai, Abdelgawad, MARLIN-ATSC, IEEE T-ITS, 2013 | yes | Crossref DOI 10.1109/TITS.2013.2255286: title ends "Methodology and Large-Scale Application on Downtown Toronto", vol 14, no 3, pp 1140-1150, Sep 2013 | **The SRS reference [7] is wrong.** It cites Transportation Research Part C, vol. 25, pp. 1-17, Dec 2012. Crossref shows that volume/page slot belongs to an unrelated paper (Qin and Khan, emergency-vehicle preemption). The correct journal paper is T-ITS 2013. |
| ElTantawy12 | El-Tantawy and Abdulhai, MARLIN-ATSC, ITSC 2012 | yes | Crossref DOI 10.1109/ITSC.2012.6338707: two authors, pp 319-326, Sep 2012 | Optional earlier conference version; the SRS's "2012" probably came from this. |
| Genders16 | Genders and Razavi, arXiv 1611.01142 | yes | arXiv API: "Using a Deep Reinforcement Learning Agent for Traffic Signal Control", submitted 3 Nov 2016 | Preprint. I did not search for a later journal version, so cite as arXiv. |
| Wei18 | Wei et al., IntelliLight, KDD 2018 | yes | Crossref DOI 10.1145/3219819.3220096 (pp 2496-2505, 19 Jul 2018) and the full PDF text (SUMO experiments; Jinan camera data; closing remarks on simulated feedback) | Note: a search result showed a second, unrelated DOI for this title; ignore it. |
| Wei19 | Wei et al., PressLight, KDD 2019 | yes | Crossref DOI 10.1145/3292500.3330949 (pp 1290-1298, 25 Jul 2019) and PDF text (CityFlow; limitation paragraph) | Seven authors. A PDF copy carries a different running title; use the DOI title. |
| Chu20 | Chu, Wang, Codeca, Li, T-ITS | yes | Crossref DOI 10.1109/TITS.2019.2901791: vol 21, no 3, pp 1086-1095, Mar 2020; arXiv 1903.04527 | Candidate said 2019/2020. Cite as **2020** (the 2019 date is the early-access/arXiv date). |
| Mannion16 | Mannion, Duggan, Howley, experimental review of RL for ATSC | yes | Crossref DOI 10.1007/978-3-319-25808-9_4: **book chapter** in *Autonomic Road Transport Support Systems* (Springer, Cham), pp 47-66, 2016 | Not a journal paper. Editors not confirmed, so omit them. |
| Lopez18 | Alvarez Lopez et al., SUMO, ITSC 2018 | yes | Crossref DOI 10.1109/ITSC.2018.8569938: ten authors, first author **Pablo Alvarez Lopez**, pp 2575-2582, Nov 2018 | Surname is "Alvarez Lopez" (two words). |
| Raffin21 | Raffin et al., Stable-Baselines3, JMLR | yes | jmlr.org/papers/v22/20-1364.html opened: six authors, 22(268):1-8, 2021 | Installed version in the repo is 2.8.0 (PyPI release exists, 1 Apr 2026). |
| Schulman17 | Schulman et al., PPO | yes | arXiv API 1707.06347, five authors, submitted 20 Jul 2017 | arXiv only. |
| Towers24 | Towers et al., Gymnasium | yes | arXiv API 2407.17032, 16 authors, submitted 24 Jul 2024 | Use "et al." Installed version 1.2.3 (PyPI release exists). |
| Ultra_repo | Jocher, Qiu, Chaurasia, Ultralytics YOLO | yes | Repository CITATION.cff: type software, authors **Jocher, Qiu, Chaurasia (that order)**, version 8.0.0, released 2023-01-10, AGPL-3.0; PyPI confirms **ultralytics 8.4.38** exists (uploaded 2026-04-16) | The cff's newer "preferred citation" is a paper on a later model (YOLO26), not YOLOv8; for YOLOv8 cite the software entry and say which version you ran. |
| Ultra_docs | Ultralytics YOLOv8 docs page | yes | docs.ultralytics.com/models/yolov8/ opened: released Jan 2023, COCO-pretrained, detection/segmentation/classification/pose/OBB | |
| Redmon16 | Redmon et al., YOLO, CVPR 2016 | yes | Crossref DOI 10.1109/CVPR.2016.91, pp 779-788, Jun 2016 | |
| Lin14 | Lin et al., Microsoft COCO, ECCV 2014 | yes | Crossref DOI 10.1007/978-3-319-10602-1_48, eight authors, pp 740-755 | LNCS volume number not shown by Crossref; omit. |
| Zhang22 | Zhang et al., ByteTrack, ECCV 2022 | yes | Crossref DOI 10.1007/978-3-031-20047-2_1, nine authors, pp 1-21 | Used only in tools/counts_to_profile.py (not yet run). |
| Wojke17 | Wojke, Bewley, Paulus, DeepSORT, ICIP 2017 | yes | Crossref DOI 10.1109/ICIP.2017.8296962, pp 3645-3649, Sep 2017 | Background only; project_facts.md confirms DeepSORT is not implemented. |
| Bradski00 | Bradski, "The OpenCV Library", Dr. Dobb's Journal, 2000 | partly | OpenCV forum thread (30 May 2022) states the article appeared in Dr. Dobb's Journal on 1 Nov 2000; the drdobbs.com HTML copy did not resolve from here | Volume and pages (often quoted as 25(11), 120-125) **not verified**. Safer: cite the package page [opencv-python] and mention Bradski only as the library's originator, or confirm the issue in a library. |
| OpenCV_pkg | opencv-python 4.13.0.92, PyPI | yes | pypi.org/project/opencv-python/4.13.0.92/ opened: released 5 Feb 2026, Apache-2.0, hosted under the OpenCV GitHub organisation | opencv.org itself returned 403. |
| FastAPI_doc | FastAPI documentation | yes | fastapi.tiangolo.com opened: creator credited as Sebastian Ramirez; MIT; built on Starlette and Pydantic. PyPI confirms fastapi 0.136.0 exists | |
| React_doc | React documentation | yes | react.dev/learn opened ("Quick Start"); react.dev home page returned an error to my fetch, so I cite /learn | Repo uses React 19.2.5 (from project_facts.md). Copyright holder not read; cite as "React" with URL. |
| Uno_doc | Arduino UNO R3 documentation | yes | docs.arduino.cc/hardware/uno-rev3/ opened: ATmega328P, 14 digital I/O pins (6 PWM), 16 MHz | Page lists no operating voltage in what I could read; do not quote 5 V from this page. |
| pySerial_doc | pySerial documentation | yes | pyserial.readthedocs.io opened (pySerial 3.5 docs); PyPI lists author Chris Liechti, BSD, version 3.5 uploaded 2020-11-23 | |
| SUMO_doc | SUMO user documentation | yes | sumo.dlr.de/docs/ opened: open-source, microscopic, continuous traffic simulation; developers at DLR Institute of Transportation Systems; EPL-2.0 | Repo uses 1.27.1. |
| Sutton18 | Sutton and Barto, RL: An Introduction, 2nd ed. | partly | ISBN 978-0-262-03924-6 matched in several catalogue records (MIT Press imprint, 2018, 2nd ed.); MIT Press page returned 403 | Page count differs by catalogue (526 vs 552); omit pages. |
| Wei_survey | Wei, Zheng, Gayah, Li, survey of signal control | yes | arXiv abs/1904.08117 opened: four authors, v1 17 Apr 2019, v3 16 Jan 2020 | arXiv preprint; no journal ref listed. Optional. |
| Fontaine15 | Fontaine, Ma, Hu, VDOT adaptive signal pilot (InSync) | yes | ROSA P record dot/29013 plus full report text read: VCTIR 15-R24, Jun 2015; camera at each intersection feeding an InSync processor; benefits conditional; side-street delay usually rose; needs good detection and communications | State DOT report, independent of the vendor. |
| SafeCity_APP | APP, Safe City inauguration | yes | app.com.pk/?p=18632 opened: Interior Minister Chaudhry Nisar Ali Khan, about 1,950 cameras, command and control centre in H-11 | Page prints "June 6" without a year; ProPakistani below dates the same event 6 Jun 2016. |
| SafeCity_PP | ProPakistani, 6 Jun 2016 | yes | Page opened: 1,950 CCTV cameras, 500 km fibre, eLTE 4G, 72-screen command centre; CCTV used to monitor traffic violations and issue tickets by registration number | News report, not an official document. |
| AI_signals_APP | APP via Aaj, 17 Jul 2026 | yes | Page opened: DG Safe City / DIG Traffic Muhammad Haroon Joiya chaired a review meeting with CDA and the Safe City technical team on AI-powered signals under the Safe City Expansion Project; planning stage, no intersection count or date | Strong, recent, and relevant to the Problem Statement. |
| AI_signals_PW | PakWheels blog, 20 Jul 2026 | yes (secondary) | Page opened: plan covers "all major intersections", HD cameras plus deep learning, CDA and One Network (Private) Limited at the meeting; criticises static timers | A car-portal blog, so use only as a secondary pointer; the wording about "rigid timers" is the blog's, not the police's. |
| CDA19 | Zameen News, 17 Jul 2019 | yes (secondary) | Page opened: CDA proposed 20 smart signals in a first phase, optical sensors counting vehicles | Whether it was ever built is **not confirmed**. |
| ITP25 | APP, ITP 2025 statistics | yes | Page opened: violations down 45%, accidents down 22%, traffic flow improved 35%, more than 762,500 enforcement actions | Page shows "Dec 23" but no year in the text I got; content is about 2025. The 35% flow figure is the police's own claim and is credited to underpasses and road projects, not signals. |
| Veh25 | APP, vehicles registered 2025 | yes | Page opened: 137,259 vehicles registered in Islamabad in 2025; Rs 22.10 bn token tax | A flow of new registrations, not the fleet size. Year not printed in the dateline ("Dec 31"). |
| FridayTimes26 | Janjua, Friday Times, 21 Aug 2026 | partly | Page opened: IPRI 2022 study count of daily expressway traffic (63,338 light plus 4,664 other vehicles, Koral Chowk to Faizabad, 10:00-21:00) | Author's other numbers (1.7 million registered vehicles; ITP strength 696) have **no named source** in the article. Do not use those. |
| WHO_PAK | WHO road safety country profile, Pakistan | partly | WHO PDF downloaded text: WHO estimate 27,568 road deaths (95% CI 23,854-31,282) in 2021, 11.9 per 100,000, against 5,816 reported deaths; page dated 30 Apr 2024 | The table text extracted in a jumbled order; the mapping above is consistent (27,568 / 231.4 M is about 11.9 per 100,000) but **check the PDF by eye**. National, not Islamabad. |
| SRS_other | SRS refs [6], [8], [9], [10] | no | Crossref searches: [6] Sommer and Dressler is IEEE Commun. Mag. vol 46 no 11 pp 132-137, **2008**, on mobility models (not 2014 vol 52); [8] Hasan, Das, Akhand has no match under that title/journal (nearest are a 2021 ICEEICT paper and a 2022 book chapter); [9] Dasaripally: no match; [10] Kong, Chen, Liu is IEEE Intelligent Transportation Systems Magazine vol 1 no 1 pp 37-42, **2009**, not T-VT 2013 | Not part of this task, but they should not be copied into the final report. |
| DROPPED | (see section 4) | no | | |

---

## 2. Final reference list (IEEE style)

The university template groups entries as Book, Article in a Journal, Articles from Conference Proceedings (published), World Wide Web. Format below is IEEE; if the template insists on "Author. Title. Journal, vol., pp., date.", reorder the same fields. Each entry ends with the report sections it best supports.

### Book

[1] R. S. Sutton and A. G. Barto, *Reinforcement Learning: An Introduction*, 2nd ed. Cambridge, MA, USA: MIT Press, 2018. ISBN 978-0-262-03924-6. *(4.1 methodology: PPO and policy-gradient background.)*

[2] F. V. Webster, *Traffic Signal Settings*, Road Research Technical Paper No. 39. London, U.K.: H.M.S.O., 1958. *(1.8 literature review; 1.8.2 related systems: fixed-time baseline.)*

[3] P. Mannion, J. Duggan, and E. Howley, "An experimental review of reinforcement learning algorithms for adaptive traffic signal control," in *Autonomic Road Transport Support Systems*. Cham, Switzerland: Springer, 2016, pp. 47-66, doi: 10.1007/978-3-319-25808-9_4. *(1.8 literature review.)*

### Article in a Journal

[4] A. G. Sims and K. W. Dobinson, "The Sydney coordinated adaptive traffic (SCAT) system philosophy and benefits," *IEEE Trans. Veh. Technol.*, vol. 29, no. 2, pp. 130-137, May 1980, doi: 10.1109/T-VT.1980.23833. *(1.8.2 related systems: SCATS.)*

[5] P. B. Hunt, D. I. Robertson, R. D. Bretherton, and M. C. Royle, "The SCOOT on-line traffic signal optimisation technique," *Traffic Eng. Control*, vol. 23, no. 4, pp. 190-192, Apr. 1982. [Online]. Available: https://trid.trb.org/View/186640 (catalogue record; no DOI). *(1.8.2 related systems: SCOOT.)*

[6] B. Abdulhai, R. Pringle, and G. J. Karakoulas, "Reinforcement learning for true adaptive traffic signal control," *J. Transp. Eng.*, vol. 129, no. 3, pp. 278-285, May 2003, doi: 10.1061/(ASCE)0733-947X(2003)129:3(278). *(1.8 literature review.)*

[7] S. El-Tantawy, B. Abdulhai, and H. Abdelgawad, "Multiagent reinforcement learning for integrated network of adaptive traffic signal controllers (MARLIN-ATSC): Methodology and large-scale application on Downtown Toronto," *IEEE Trans. Intell. Transp. Syst.*, vol. 14, no. 3, pp. 1140-1150, Sep. 2013, doi: 10.1109/TITS.2013.2255286. *(1.8 literature review. Replaces SRS [7].)*

[8] T. Chu, J. Wang, L. Codeca, and Z. Li, "Multi-agent deep reinforcement learning for large-scale traffic signal control," *IEEE Trans. Intell. Transp. Syst.*, vol. 21, no. 3, pp. 1086-1095, Mar. 2020, doi: 10.1109/TITS.2019.2901791. *(1.8 literature review.)*

[9] A. Raffin, A. Hill, A. Gleave, A. Kanervisto, M. Ernestus, and N. Dormann, "Stable-Baselines3: Reliable reinforcement learning implementations," *J. Mach. Learn. Res.*, vol. 22, no. 268, pp. 1-8, 2021. [Online]. Available: https://jmlr.org/papers/v22/20-1364.html *(4.1 methodology; 4.4 APIs and libraries.)*

[10] G. Bradski, "The OpenCV library," *Dr. Dobb's J. Softw. Tools*, Nov. 2000. **[Volume and pages unverified; confirm in a library or replace with [31].]** *(4.4 APIs and libraries.)*

### Articles from Conference Proceedings (published)

[11] S. F. Smith, G. J. Barlow, X.-F. Xie, and Z. B. Rubinstein, "SURTRAC: Scalable urban traffic control," presented at the 92nd Annu. Meeting Transp. Res. Board, 2013. [Online]. Available: https://publications.ri.cmu.edu/storage/publications/pub_files/2013/1/13-0315.pdf. Accessed: Oct. 19, 2026. *(1.8.2 related systems: Surtrac.)*

[12] H. Wei, G. Zheng, H. Yao, and Z. Li, "IntelliLight: A reinforcement learning approach for intelligent traffic light control," in *Proc. 24th ACM SIGKDD Int. Conf. Knowl. Discovery Data Mining (KDD '18)*, London, U.K., Aug. 2018, pp. 2496-2505, doi: 10.1145/3219819.3220096. *(1.8 literature review; 1.8.2 related systems.)*

[13] H. Wei, C. Chen, G. Zheng, K. Wu, V. Gayah, K. Xu, and Z. Li, "PressLight: Learning max pressure control to coordinate traffic signals in arterial network," in *Proc. 25th ACM SIGKDD Int. Conf. Knowl. Discovery Data Mining (KDD '19)*, Anchorage, AK, USA, Aug. 2019, pp. 1290-1298, doi: 10.1145/3292500.3330949. *(1.8 literature review; 1.8.2 related systems.)*

[14] S. El-Tantawy and B. Abdulhai, "Multi-agent reinforcement learning for integrated network of adaptive traffic signal controllers (MARLIN-ATSC)," in *Proc. 15th Int. IEEE Conf. Intell. Transp. Syst. (ITSC)*, Sep. 2012, pp. 319-326, doi: 10.1109/ITSC.2012.6338707. *(1.8 literature review; optional, cite with [7] or instead of it only if you want the 2012 conference version.)*

[15] P. Alvarez Lopez, E. Wiessner, M. Behrisch, L. Bieker-Walz, J. Erdmann, Y.-P. Floetteroed, R. Hilbrich, L. Luecken, J. Rummel, and P. Wagner, "Microscopic traffic simulation using SUMO," in *Proc. 21st Int. Conf. Intell. Transp. Syst. (ITSC)*, Nov. 2018, pp. 2575-2582, doi: 10.1109/ITSC.2018.8569938. *(4.1 methodology: simulation environment.)* (Author names transliterated without diacritics, as in Crossref; add them if the template wants them.)

[16] J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, "You only look once: Unified, real-time object detection," in *Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)*, Jun. 2016, pp. 779-788, doi: 10.1109/CVPR.2016.91. *(4.1 methodology: perception; 1.1 overview.)*

[17] T.-Y. Lin *et al.*, "Microsoft COCO: Common objects in context," in *Computer Vision - ECCV 2014* (Lecture Notes in Computer Science), 2014, pp. 740-755, doi: 10.1007/978-3-319-10602-1_48. *(4.1 methodology: pretrained COCO weights.)*

[18] Y. Zhang *et al.*, "ByteTrack: Multi-object tracking by associating every detection box," in *Computer Vision - ECCV 2022* (Lecture Notes in Computer Science). Cham, Switzerland: Springer, 2022, pp. 1-21, doi: 10.1007/978-3-031-20047-2_1. *(4.1 methodology: offline demand-profile tool only.)*

[19] N. Wojke, A. Bewley, and D. Paulus, "Simple online and realtime tracking with a deep association metric," in *Proc. IEEE Int. Conf. Image Process. (ICIP)*, Sep. 2017, pp. 3645-3649, doi: 10.1109/ICIP.2017.8296962. *(1.8 background only; state explicitly that DeepSORT is not implemented.)*

### World Wide Web

[20] W. Genders and S. Razavi, "Using a deep reinforcement learning agent for traffic signal control," arXiv:1611.01142, Nov. 2016. [Online]. Available: https://arxiv.org/abs/1611.01142. Accessed: Oct. 19, 2026. *(1.8 literature review.)*

[21] J. Schulman, F. Wolski, P. Dhariwal, A. Radford, and O. Klimov, "Proximal policy optimization algorithms," arXiv:1707.06347, Jul. 2017. [Online]. Available: https://arxiv.org/abs/1707.06347. Accessed: Oct. 19, 2026. *(4.1 methodology.)*

[22] M. Towers *et al.*, "Gymnasium: A standard interface for reinforcement learning environments," arXiv:2407.17032, Jul. 2024. [Online]. Available: https://arxiv.org/abs/2407.17032. Accessed: Oct. 19, 2026. *(4.1 methodology; 4.4 APIs.)*

[23] H. Wei, G. Zheng, V. Gayah, and Z. Li, "A survey on traffic signal control methods," arXiv:1904.08117, Apr. 2019 (rev. Jan. 2020). [Online]. Available: https://arxiv.org/abs/1904.08117. Accessed: Oct. 19, 2026. *(1.8 literature review; optional.)*

[24] G. Jocher, J. Qiu, and A. Chaurasia, "Ultralytics YOLO," version 8.4.38 [Software], Ultralytics, 2023. [Online]. Available: https://github.com/ultralytics/ultralytics. Accessed: Oct. 19, 2026. *(4.1 methodology; 4.4 APIs. Version 8.4.38 is on PyPI, uploaded 16 Apr 2026; YOLOv8 first released 10 Jan 2023.)*

[25] Ultralytics, "Explore Ultralytics YOLOv8," Ultralytics Docs. [Online]. Available: https://docs.ultralytics.com/models/yolov8/. Accessed: Oct. 19, 2026. *(4.1 methodology; 4.4 APIs.)*

[26] S. Ramirez, "FastAPI," FastAPI documentation. [Online]. Available: https://fastapi.tiangolo.com/. Accessed: Oct. 19, 2026. *(4.4 APIs. Creator credit read on the page; server runs FastAPI 0.136.0.)*

[27] "React: Quick start," React documentation. [Online]. Available: https://react.dev/learn. Accessed: Oct. 19, 2026. *(4.4 APIs; dashboard.)*

[28] Arduino, "UNO R3," Arduino Docs. [Online]. Available: https://docs.arduino.cc/hardware/uno-rev3/. Accessed: Oct. 19, 2026. *(4.1 methodology: hardware prototype; 4.4.)*

[29] C. Liechti, "pySerial documentation," v3.5. [Online]. Available: https://pyserial.readthedocs.io/en/latest/. Accessed: Oct. 19, 2026. *(4.4 APIs: serial link to Arduino.)*

[30] "SUMO user documentation," Eclipse SUMO / German Aerospace Center (DLR). [Online]. Available: https://sumo.dlr.de/docs/. Accessed: Oct. 19, 2026. *(4.1 methodology; 4.4 APIs.)*

[31] OpenCV Team, "opencv-python 4.13.0.92," Python Package Index. [Online]. Available: https://pypi.org/project/opencv-python/4.13.0.92/. Accessed: Oct. 19, 2026. *(4.4 APIs: use with or instead of [10].)*

[32] Transport for NSW, "About us," SCATS. [Online]. Available: https://www.scats.nsw.gov.au/organisation/about-us. Accessed: Oct. 19, 2026. *(1.8.2 related systems: SCATS today.)*

[33] Transport for NSW, "Traffic signal operation," TS 05493 (RTA-TC-106 Manual), Nov. 18, 2024. [Online]. Available: https://standards.transport.nsw.gov.au/_entity/annotation/5c3b61e9-4ea5-ef11-b8e9-000d3a6b1b0b. Accessed: Oct. 19, 2026. *(1.8.2 related systems: SCATS detection and regional computers. Document is stamped superseded; check the current edition.)*

[34] TRL Software, "SCOOT," product page. [Online]. Available: https://trlsoftware.com/products/traffic-control/scoot/. Accessed: Oct. 19, 2026. *(1.8.2 related systems: SCOOT today.)*

[35] TRL Software, "SCOOT version history." [Online]. Available: https://trlsoftware.com/software/intelligent-signal-control/scoot/scoot-version-history/. Accessed: Oct. 19, 2026. *(1.8.2 related systems.)*

[36] M. D. Fontaine, J. Ma, and J. Hu, "Evaluation of the Virginia Department of Transportation adaptive signal control technology pilot project," Virginia Center for Transportation Innovation and Research, Charlottesville, VA, USA, Rep. VCTIR 15-R24, Jun. 2015. [Online]. Available: https://rosap.ntl.bts.gov/view/dot/29013. Accessed: Oct. 19, 2026. *(1.8.2 related systems: camera-based commercial product InSync.)*

[37] Associated Press of Pakistan, "Ch. Nisar inaugurates Islamabad Safe City Project," APP. [Online]. Available: https://www.app.com.pk/?p=18632. Accessed: Oct. 19, 2026. *(1.1 overview; Problem Statement. Event dated 6 Jun 2016 by [38].)*

[38] A. Yusufzai, "1950 facial recognition cameras can track anyone in Islamabad in minutes," ProPakistani, Jun. 6, 2016. [Online]. Available: https://propakistani.pk/2016/06/06/1950-facial-recognition-cameras-can-track-anyone-in-islamabad-in-minutes/. Accessed: Oct. 19, 2026. *(1.1 overview; Problem Statement.)*

[39] Associated Press of Pakistan, "Safe City to install AI-powered traffic signals across Islamabad," Aaj English TV, Jul. 17, 2026. [Online]. Available: https://english.aaj.tv/news/330463967/safe-city-to-install-ai-powered-traffic-signals-across-islamabad. Accessed: Oct. 19, 2026. *(1.1 overview; Problem Statement; 1.8.2.)*

[40] A. Habib, "Goodbye static timers: Islamabad to launch AI-powered smart traffic signals," PakWheels Blog, Jul. 20, 2026. [Online]. Available: https://www.pakwheels.com/blog/goodbye-static-timers-islamabad-to-launch-ai-powered-smart-traffic-signals/. Accessed: Oct. 19, 2026. *(Problem Statement; secondary source only.)*

[41] "CDA to install smart traffic signals in Islamabad," Zameen News, Jul. 17, 2019. [Online]. Available: https://www.zameen.com/news/cda-install-smart-traffic-signals-islamabad.html. Accessed: Oct. 19, 2026. *(Problem Statement; secondary; outcome unconfirmed.)*

[42] Associated Press of Pakistan, "ITP records 45pc drop in violations, 22pc decline in road accidents in 2025: CTO Hamza," APP, Dec. 2025. [Online]. Available: https://www.app.com.pk/?p=1134614. Accessed: Oct. 19, 2026. *(Problem Statement.)* **[Year inferred from content; confirm on the live page.]**

[43] Associated Press of Pakistan, "137,259 vehicles registered in 2025 as excise deptt collects Rs 22.10 bn in token tax," APP, Dec. 2025. [Online]. Available: https://www.app.com.pk/?p=1138694. Accessed: Oct. 19, 2026. *(Problem Statement.)* **[Year inferred from content; confirm on the live page.]**

[44] R. W. Janjua, "Resilience of Islamabad road infrastructure," The Friday Times, Aug. 21, 2026. [Online]. Available: https://www.thefridaytimes.com/21-Aug-2026/resilience-islamabad-road-infrastructure. Accessed: Oct. 19, 2026. *(Problem Statement; opinion piece, use only the IPRI-attributed count.)*

[45] World Health Organization, "Road safety Pakistan 2023 country profile," *Global Status Report on Road Safety 2023*, Apr. 30, 2024. [Online]. Available: https://who.int/publications/m/item/road-safety-pak-2023-country-profile. Accessed: Oct. 19, 2026. *(Problem Statement; national road-safety context only.)*

---

## 3. Pakistan and Islamabad context: what can safely be said

Each statement below can be traced to the numbered source. Paraphrase it; do not copy sentences.

1. **Safe City scale at launch.** The Islamabad Safe City project was inaugurated by the Interior Minister on 6 June 2016, with about 1,950 CCTV cameras and a command and control centre in sector H-11 [37], [38]. ProPakistani also reports that the CCTV feeds are meant to be used to monitor traffic violations, with tickets sent by registration number [38]. These are news reports of the inauguration; I could not open the official Safe City pages (the islamabadpolice.gov.pk/sc URLs returned 404 to my fetch).
2. **Safe City plans AI traffic signals (July 2026).** On 17 July 2026 APP reported that the head of Safe City, who is also DIG Traffic, chaired a meeting with CDA and the Safe City technical team to review installing AI-powered signals under the Safe City Expansion Project, aimed at easing congestion and improving flow; the project was at the planning stage, with no intersection count or date given [39]. A PakWheels post three days later says the plan covers all major intersections and uses HD cameras with deep learning, and criticises fixed countdown timers [40]. Use [39] as the main source and [40] only as a pointer.
   - Consequence for the report: this supports the claim that camera-based adaptive signals are a live local priority. It also means Signal-IQ is **not** unique in concept, so do not describe the idea as new in Islamabad.
3. **Earlier smart-signal proposal.** In July 2019 CDA was reported to be proposing 20 smart signals, using optical sensors to count vehicles, in a first phase [41]. Whether they were installed is unconfirmed.
4. **Police-reported 2025 figures.** ITP reported a 45% fall in violations, a 22% fall in road accidents, and a 35% improvement in traffic flow for 2025, with more than 762,500 enforcement actions; the flow gain was attributed to underpasses and similar road projects, not to signal control [42]. Islamabad recorded 137,259 new vehicle registrations in 2025 (new registrations, not total fleet) [43].
5. **Corridor traffic count.** A 2022 IPRI study, as cited by [44], counted about 63,338 light vehicles and 4,664 other vehicles per day (10:00-21:00 count) on the Expressway between Koral Chowk and Faizabad. This is second-hand; read the IPRI study itself before using it.
6. **National road-safety context (not congestion).** WHO's 2023 country profile gives an estimated 27,568 road deaths in Pakistan in 2021 (11.9 per 100,000) against 5,816 reported [45]. Verify the table by eye before use, and note it says nothing specific about signals or Islamabad.

I found **no** reputable, checkable figure for Islamabad signal counts, signal-related delay, or fixed-time versus adaptive operation. The TomTom Traffic Index landing page did not show Pakistani cities; Numbeo and CEIC figures turned up only through summaries and are user-contributed or methodology-free, so they are excluded.

---

## 4. Dropped or not usable

| Item | Reason |
|---|---|
| SRS [7], El-Tantawy et al., Transp. Res. Part C, vol. 25, pp. 1-17, Dec 2012 | The citation does not exist as written. That journal slot is an unrelated paper (Qin and Khan). Replace with [7] (T-ITS 2013) and optionally [14]. |
| SRS [6], [8], [9], [10] | Metadata does not match any Crossref record (see table row SRS_other). |
| "1.7 million registered vehicles in Islamabad" | Appears in an opinion article with no named source; a second pass at the same figure turned up in a satirical piece. Not usable as a statistic. |
| Safe City website claim of "2,500+ cameras by June 2023" | Seen only in a search-engine summary of islamabadpolice.gov.pk/sc/aboutus.php; the page itself returned 404 when fetched. Unverified, dropped. |
| Bloomberg (Nov 2019) claim that half of Safe City cameras were out of order | The article returned 403; I only saw a secondary summary. Dropped. If wanted, open the article yourself. |
| ITP e-challan totals (e.g., 0.274 million tickets) and "800,000 vehicles actioned in 2024" | Seen only in search summaries (ProPakistani, ARY); pages not opened. Dropped. |
| Numbeo, CEIC and TomTom figures for Pakistan | No figure for Islamabad located; sources are secondary or methodology-free. |
| Transport for NSW SCATS Core brochure (2022) | Returned 403; its figures are not used. |
| Siemens page for SCOOT | No such page found; TRL Software (the current vendor) used instead. |

## 5. Hand-check list

1. [10] Bradski: volume and pages.
2. [2] Webster: cite without page count (catalogues disagree: 44 or 45).
3. [33] TfNSW standard: it is stamped superseded; find the current edition or soften the sentence.
4. [42], [43]: confirm the year on the live APP pages.
5. [45]: read the WHO PDF table to confirm which number is "reported" and which is "estimated".
6. The Safe City official site: open it in a browser and, if the camera count there is current, use it instead of the 2016 figure.
7. Diacritics in author names ([8] Codec&agrave;, [15] Fl&ouml;tter&ouml;d, L&uuml;cken) if the template requires them.

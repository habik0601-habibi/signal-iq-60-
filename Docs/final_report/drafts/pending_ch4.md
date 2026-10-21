# Pending items for Chapter 4

- [PENDING: vendor COCO mAP] used in Section 4.2, paragraph "YOLO model evaluation". No references_verified.md exists yet; add the Ultralytics-published COCO mAP for YOLOv8n and YOLOv8m (labelled as vendor-published, not measured on local footage) once verified.
- Missing figure file diagrams/fig_reward_curve.png (Figure reward, Section 4.2). Plot ep_rew_mean vs total_timesteps from signal_iq/results/train_log.txt (147 points, -120 to -136, min -198, max -113).
- Missing figure file diagrams/fig_validation_curve.png (Figure validation, Section 4.2). Plot the 16 validation scores (0, 100k ... 1.5M steps): 0.995, 0.994, 1.006, 0.998, 0.993, 0.989, 0.995, 1.001, 0.993, 1.005, 1.009, 1.006, 1.004, 0.998, 1.012, 1.018; mark 500,000 steps and the 1.0 line.
- Missing figure file diagrams/fig_eval_wait.png (Figure eval_wait_fig). Data: Table eval_wait.
- Chapter 4 does not quote the test count (now 51); Appendix D says 41 and should be updated.
- Not measured, stated as such in the text: YOLO accuracy on local footage; live-stream (RTSP/camera) frame gap; difference between SUMO halting definition and the two-frame stopped test; reason for different vehicle counts across controllers in the rush periods.
- Section 4.6: start_all.BAT video uses the default YOLOv8m (about 7 FPS on this CPU); only the manual edge command with YOLOv8n keeps the 1 s tick. Decide whether to change the launcher.
- Condensed version: tables features, bo_support, processes, sumo_setup and figures ui_allred, ui_api were removed (ids no longer exist); original saved in drafts/_backup/ch04_implementation.orig.md.

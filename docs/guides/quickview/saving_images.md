# Saving images {#save-vis}

<script setup>
import MdiIcon from "../../.vitepress/theme/MdiIcon.vue";
</script>

In addition to [saving the state](/guides/quickview/file_selection#state-files)
of the current session so that the analysis can be resumed later,
QuickView can save a visualization as a PNG image or export a series of PNG frames.

![image download](./screenshots/image_download.png){ width="30%", align=right }

Click <MdiIcon name="mdi-camera-outline" label="Capture viewport as png" /> near the end of the vertical
toolbar to save the entire viewport—in its current layout—to the local computer as a `.png` file.
The red box in the screenshot marks the toolbar camera.
The filename starts with `Viewport`. QuickView appends the names of the dimensions
available for animation and their current slice indices. For example, `Viewport-lev-71.png`
captures the viewport at `lev` index 71.

Click <MdiIcon name="mdi-camera-outline" label="Capture as png" /> next to the variable name inside a view panel
to save that single view as a `.png` file. The red arrow in the screenshot points to this camera.
The filename starts with the variable name, followed by the same dimension names and indices.
For example, `aero_tau_sw-lev-71-swband-00.png` is an image of variable `aero_tau_sw`
at `lev` index 71 and `swband` index 0.

In the screenshot below, `lev` is selected at the left end of the animation control panel,
and the export menu is open at the right. To export frames along the selected dimension,
click <MdiIcon name="mdi-download-multiple-outline" label="Export animation (ZIP)" /> to open the menu.
Select **Viewport** for the full layout, individual variables for separate views, or both.
Click **Export animation** to scan through the indices of the selected dimension.
QuickView saves the PNG frames in `quickview-animation.zip`. The frames can be combined into an animation with another tool.

![animation download](./screenshots/animation_download.png){ width="95%" style="margin: 0rem 0 2rem 0rem" }

![animation in progress](./screenshots/animation_scan_in_progress.png){ width="10%", align=right }

A circle spins around the download button while the scan is in progress, as shown in the screenshot.
Click the button again to stop the scan early. The ZIP file contains the frames captured before the scan stopped.

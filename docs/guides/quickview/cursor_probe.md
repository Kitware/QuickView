# The cursor probe in QuickView {#cursor-probe}

<script setup>
import MdiIcon from "../../.vitepress/theme/MdiIcon.vue";
</script>

Starting with version 2.8.3, QuickView provides a cursor probe for inspecting data values at the cursor location. Two probe modes are available.

- <MdiIcon name="mdi-cursor-default-gesture-outline" label="Extract information on hover" />.
  The probe updates continuously as the cursor moves over contour plots in the viewport.
- <MdiIcon name="mdi-cursor-default-click-outline" label="Extract information on click" />.
  The probe updates only when the user clicks a location in a contour plot.
  This mode may provide better responsiveness when working with very large datasets.

In both modes, information associated with the cursor location is displayed in
an information panel, as shown in the screenshot below.
The latitude and longitude of the cursor location are shown at the top,
followed by the name and value of the variable in the current view, as well as
the names and values of the other variables displayed in the viewport.
For variables with non-horizontal dimensions, the panel reports values from the
current data slice at the probed location.

The cursor probe is inactive by default and can be activated by
clicking either probe button in any view. The selected mode applies to the entire viewport.

![cursor probe](./screenshots/cursor_probe.png){ width="100%" }

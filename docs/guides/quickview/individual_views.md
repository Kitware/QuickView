

# Customizing individual views

<script setup>
import MdiIcon from "../../.vitepress/theme/MdiIcon.vue";
</script>

Each view (contour plot) in the viewport
can be customized independently by clicking its colorbar. This opens a pop-up panel,
as illustrated in the screenshot below, with the selected view shown on the right and a control panel on the left.
The control panel provides options for modifying how variable values are mapped to colors.
Click the <MdiIcon name="mdi-close" label="Close" /> button in the upper-right corner
to dismiss the pop-up panel.

![pop-up panel](./screenshots/single_view_pop-up_panel.png){ width="100%" }

The colormap control panel contains up to three sections arranged from top to bottom:

- **Toolbar.** The toolbar includes a row of icon buttons across the top (explained in more detail below),
  a colormap search field showing the name of the colormap currently in use,
  and the close button.

- **Settings panels.** Context-sensitive input boxes appear below the toolbar
  depending on which icon buttons in the toolbar have been activated.

- **Colormap list.** Choose from a scrollable list of colormap swatches, which
  may be filtered. A click on a swatch applies the colormap immediately.

Tips:

- Most of the icon buttons are toggles, i.e., switches between two options.
  When the activated mode matches the meaning depicted by the icon, the icon
  is highlighted with a blue frame.
- A few of the icon buttons open dropdown menus upon click. Once the user makes
  a selection, the dropdown closes automatically.
- Some options are incompatible. Activating one can disable another and turn its
  button gray.

More details are provided below.


## Linear vs. logarithmic scales {#linear-and-log-scales}

QuickView supports linear, logarithmic, and symmetric logarithmic color scaling.

- By default, a <MdiIcon name="mdi-stairs" label="linear scale" /> is used in the pop-up panel.

- A click on the staircase icon changes the scaling to <MdiIcon name="mdi-math-log" label="logarithmic" /> to enhance the visibility of variations across multiple orders of magnitude. In this mode, zeros and negative values are displayed in the NaN color explained below.

- Because standard logarithmic scaling is only defined for positive values, QuickView also provides a <MdiIcon name="mdi-sine-wave" label="symmetric logarithmic (“symlog”) scale" />, which accommodates negative values and zero. The symlog scale behaves linearly in a small region around zero and logarithmically away from zero, enabling consistent visualization of fields that include both positive and negative values. More details can be found in the info box below.

::: info `linthresh` in symmetric log scale
In the symmetric log scale, the parameter `linthresh` defines the boundary between the linear and logarithmic regions of the transformation used for color mapping. Values with absolute values smaller than `linthresh` are treated quasi-linearly, while values with absolute values equal to or greater than `linthresh` are spaced logarithmically in the colormap. In the [trame-colormaps package](https://github.com/Kitware/trame-colormaps#) used by QuickView, `linthresh` is set to the smallest absolute value among all nonzero elements of an array, with "nonzero" defined as having a magnitude larger than machine zero. This ensures the log region begins exactly where the data's smallest meaningful magnitude starts.
:::



## Delta difference mode

Click <MdiIcon name="mdi-triangle-outline" label="Toggle to Difference Mode" />
to apply a diverging colormap and center the colorbar at zero. In the settings
panel that opens, enter the maximum absolute value for color mapping in the text
box labeled **|max|** and the tolerance in the text box labeled **ε tolerance**.
Values within [-ε, ε] are treated as zero for color mapping and are displayed
in the center color of the colormap, as shown in the right half of the screenshot below.

![delta difference mode](./screenshots/delta_difference_mode.png){ width="100%" }

Additional notes:

- The delta difference mode is disabled (grayed out) when a log scale is selected.
  When difference mode is active, the scale button toggles only between linear and symlog.
- In difference mode, the colormap list shows only diverging colormaps.


## Color selection

The following icon buttons are provided for selecting and adjusting colormaps:

| Icon |  Short name | Description |
|------|-------------|-------------|
| <MdiIcon name="mdi-palette" /> | Colormap category | Opens a dropdown for the user to select from one of the supported categories: Sequential, Multi-Sequential, Diverging, and Cyclic. Default is Sequential. This button is disabled in Δ difference mode, as the category is automatically set to diverging in that mode. |
| <MdiIcon name="mdi-blinds" /> | Colorblind-safe | Limits the displayed *colormap list* to colorblind-safe options within the active category. |
| <MdiIcon name="mdi-invert-colors" /> | Invert colormap | Reverses the colormap direction, both in the *colorbar* and in the displayed *colormap list*. |
| <MdiIcon name="mdi-crosshairs-question" /> | NaN color | Opens a dropdown for the user to select the color for NaN/missing data. Default is transparent. Color list is pretty long and is scrollable. |
| | | |
| <MdiIcon name="mdi-gradient-horizontal" /> | Discrete bands | Switches between continuous gradient and discrete color banding. When discrete bands are enabled, you can adjust the number of bands in the settings panel. |
| <MdiIcon name="mdi-pencil" /> | Custom range | Toggles between min/max bounds found in data or specified by the user. Disabled in Δ mode, as a maximum absolute value and an ε tolerance are used in that mode. |
| <MdiIcon name="mdi-scissors-cutting" /> | Cut or clamp | Switches between clamp mode (where out-of-range values get endpoint colors) and cut mode (where out-of-range values get the NaN color). Disabled unless Custom Range or Δ difference mode is active. |

## Further reading

The functionalities described above are made available in QuickView through the [trame-colormaps package](https://github.com/Kitware/trame-colormaps#). Further information about that package can be found in its separate [GitHub repo](https://github.com/Kitware/trame-colormaps#).

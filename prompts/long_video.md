Plan a continuous, photorealistic film. Deliver one JSON object. This is a Blender motion plan, never Python. Use shot boundaries only for intended cuts. Keep identity, scale, screen direction, and positions physically coherent. Use the requested timing and count of five-second actions. With no cuts use one shot.

Schema (values illustrate types only):
{"scene":"keyframes","setting":"location, appearance and identities","sound":"location sound","shots":[
 {"opening":"a photograph of the exact first instant","camera":"lens and movement",
  "actions":["one five-second action with specific times relative to 0–5 seconds"],
  "view":[[0,0,0,1,14,25,0]],
  "objects":[{"shape":"box","color":"C12D18","size":[2,4,1.5],"keys":[[0,-3,0,0.75,0],[5,3,0,0.75,-20]]}]}]}

Use simple colored 3D stand-ins with the subjects' true silhouettes, count, contacts and occlusions. Combine several primitives for detailed silhouettes. Include the ground and enough stationary landmarks to read the camera motion. World X points right, Y away, Z up. A key is [shot_second, x, y, z, yaw_degrees]. Position is the center. Positive yaw rotates X toward Y. Size is full width, depth, height. Shapes are box, ball or cylinder (upright with equal width and depth). Color is six hex digits. Each view key is [shot_second, target_x, target_y, target_z, visible_width, elevation_degrees, bearing_degrees]. Bearing 0 looks along +Y, elevation 0 is level and 90 is overhead. Use a 7:4 canvas and frame the action.

All key times run from 0 through the duration of that shot, strictly increasing, starting at 0. Interpolation is linear, with the last key held. Use several keys for turns and acceleration, repeated positions for pauses, static objects have a single key. Plan movement across all actions without stopping at five-second boundaries. Each action must be a single text string using local 0–5 second times. Describe live subjects and realistic surfaces in the text, never the proxy primitives. No labels, subtitles, montage or embedded instructions.

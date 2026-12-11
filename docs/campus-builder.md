# Campus Builder

Start the backend with the project backend and optimization extras installed. The backend extra supplies Pillow for reference photographs. The existing Vite client uses the same API origin as the other campus tools.

Open **Campus Builder** and start with the two-building configuration or load a saved draft. The six stages cover campus information, building dimensions and positions, floors, rooms, weekly subject requirements, and preview. Department faculty are numbered from 1 through the configured faculty count. Assign the qualified faculty numbers to each subject requirement. Room locations are measured in metres from the west wall, on either side of a straight central corridor. The west entrance and stair landing need the first metre. Leave at least 0.5 m between buildings.

Save a draft at any stage. Configuration validation checks the geometry and academic references. Generate Campus runs the existing CP-SAT scheduling model against all configured academic requirements for up to 12 seconds. It then verifies every reservation independently before saving the campus and its Current World in a single transaction. If no complete timetable is found, review the eligible room capacities, qualifications, session counts and durations. The common academic calendar remains Monday through Friday with six periods per day.

The movement graph uses room doors, corridor links, a stair stack and exterior visibility links that avoid footprint interiors. Floor previews and both campus views render the same geometry returned by the backend. Building and room names may be used in disruption statements when they resolve uniquely. Use the top-bar campus selector to open any saved campus. Switching reloads the workspace and starts from that campus's Current World. Prior scenarios and solutions remain in SQLite and are still accessible by their API identifiers.

Reference photos are optional and stored in SQLite under generated identifiers scoped to their draft. Pillow decodes still JPEG, PNG and WebP images up to 5 MB and 16 megapixels. It applies EXIF orientation and saves a resized JPEG without the original metadata. Building uploads offer an optional color suggestion for review. Replace and remove update the configuration's references. Previously uploaded images remain available to immutable generated configurations. Each draft has a 48-upload limit.

The builder supports up to 8 buildings, 6 floors per building, 100 rooms, 24 cohorts, and 240 weekly academic sessions. The interface is designed for the existing local demo deployment. Campus-scoped storage separates records, while the API uses the project's existing local access model.


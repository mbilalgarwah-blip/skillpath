"""Load a curated starter catalogue plus a demo student.

Run with:  python manage.py seed_demo

It is safe to run more than once: existing records are updated, not duplicated.
"""

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from core.models import (
    Career,
    CareerField,
    CareerInterest,
    CareerSkill,
    Interest,
    MajorCategory,
    Skill,
    profile_for,
)

CATEGORY_DATA = [
    {
        "name": "Computer Science & IT",
        "icon": "💻",
        "description": "Build software, protect systems, and turn data into decisions.",
        "fields": [
            ("Software Development", "Designing, writing and maintaining software."),
            ("AI & Data Science", "Analysing data and building intelligent systems."),
            ("Cybersecurity", "Protecting systems, networks and information."),
            ("Networking & Cloud", "Connecting and hosting systems on the internet."),
            ("Web & Mobile Development", "Building apps for browsers and phones."),
            ("Embedded Systems & IoT", "Programming devices that sense and act."),
            ("Game Development", "Designing and building interactive games."),
        ],
    },
    {
        "name": "Medical & Healthcare",
        "icon": "🩺",
        "description": "Care for people, diagnose conditions and improve public health.",
        "fields": [
            ("Nursing", "Front-line patient care and support."),
            ("Pharmacy", "Medicines, doses and patient safety."),
            ("Physiotherapy", "Helping people recover movement and manage pain."),
            ("Medical Laboratory Sciences", "Testing samples to support diagnosis."),
            ("Public Health", "Preventing disease across whole communities."),
        ],
    },
    {
        "name": "Engineering & Technology",
        "icon": "⚙️",
        "description": "Design and build the physical systems society depends on.",
        "fields": [
            ("Civil Engineering", "Structures, roads, water and infrastructure."),
            ("Mechanical Engineering", "Machines, engines and manufacturing."),
            ("Electrical Engineering", "Power, electronics and control systems."),
        ],
    },
    {
        "name": "Arts & Fine Arts",
        "icon": "🎨",
        "description": "Create visual and written work that communicates ideas.",
        "fields": [
            ("Graphic Design", "Visual identity, layout and digital design."),
            ("Creative Writing", "Writing for brands, publications and the web."),
        ],
    },
    {
        "name": "Business & Management",
        "icon": "📈",
        "description": "Grow organisations through marketing, finance and people.",
        "fields": [
            ("Marketing", "Reaching and persuading the right audience."),
            ("Finance", "Money, investment and business performance."),
            ("Human Resources", "Hiring, supporting and developing people."),
        ],
    },
    {
        "name": "Media, Journalism & Communication",
        "icon": "🎙️",
        "description": "Report, produce and publish stories for modern audiences.",
        "fields": [
            ("Journalism", "Researching and reporting the news."),
            ("Digital Media", "Editing and producing content for online platforms."),
        ],
    },
    {
        "name": "Natural Sciences",
        "icon": "🔬",
        "description": "Investigate how the world works through evidence.",
        "fields": [
            ("Science & Research", "Experiments, analysis and scientific writing."),
            ("Biotechnology", "Applying biology to health and industry."),
        ],
    },
    {
        "name": "Education & Teaching",
        "icon": "🎓",
        "description": "Help people learn, choose and grow.",
        "fields": [
            ("Teaching", "Planning lessons and supporting learners."),
            ("Counselling", "Guiding students through choices and challenges."),
        ],
    },
]

INTEREST_DATA = [
    ("Problem solving", "I enjoy solving logical puzzles and technical problems.",
     "Debugging, design decisions and analysis."),
    ("Programming", "I like writing code and building software.",
     "Turning an idea into a working application."),
    ("Data & numbers", "I enjoy working with data, numbers and statistics.",
     "Finding patterns and explaining them."),
    ("Security", "I am curious about protecting systems and investigating attacks.",
     "Thinking like an attacker to defend a system."),
    ("Design", "I enjoy designing visuals, layouts and attractive interfaces.",
     "Colour, type and how things look and feel."),
    ("Helping people", "I like helping, caring for and supporting other people.",
     "Work where people are at the centre."),
    ("Health & the human body", "I am interested in the human body, health and medicine.",
     "Biology, treatment and wellbeing."),
    ("Teaching", "I enjoy explaining ideas and helping others learn.",
     "Making difficult ideas clear."),
    ("Business", "I like leading teams, planning and making business decisions.",
     "Strategy, money and organisation."),
    ("Communication", "I enjoy speaking, writing and persuading an audience.",
     "Words, stories and messages that land."),
    ("Hands-on building", "I enjoy building, repairing and working with physical things.",
     "Making and fixing real objects."),
    ("Science & research", "I enjoy exploring how things work through science and research.",
     "Evidence, experiments and discovery."),
]

SKILL_DATA = {
    "Programming fundamentals (Python)": "Variables, loops, functions and files in Python.",
    "Problem solving & algorithms": "Breaking a problem into steps a computer can follow.",
    "Git & version control": "Tracking changes and collaborating on code.",
    "Databases & SQL": "Storing and querying structured data.",
    "Testing & debugging": "Finding and fixing defects with confidence.",
    "Web framework (Django)": "Building a database-backed web application in Python.",
    "Spreadsheets (Excel)": "Formulas, pivots and clean data in spreadsheets.",
    "SQL": "Querying relational databases.",
    "Statistics": "Averages, distributions and what a result really means.",
    "Data visualisation": "Charts and dashboards that explain data.",
    "Python for data analysis": "Pandas and notebooks for analysis.",
    "Business communication": "Explaining findings to non-technical people.",
    "Networking fundamentals": "IP, DNS, ports, routing and the OSI model.",
    "Linux basics": "The command line, permissions and services.",
    "Security fundamentals": "Threats, controls, risk and defence in depth.",
    "Scripting (Python)": "Automating small tasks with short scripts.",
    "Incident response": "Detecting, containing and learning from attacks.",
    "Security communication": "Reporting risk clearly to colleagues.",
    "Docker": "Packaging an application into a portable container.",
    "CI/CD with Jenkins": "Automating build, test and deployment pipelines.",
    "Cloud fundamentals (AWS)": "Servers, storage, networking and cost on AWS.",
    "Programming fundamentals": "Core syntax and program structure.",
    "Mobile UI design": "Touch-friendly screens and navigation.",
    "Working with APIs": "Reading and writing data over HTTP.",
    "Testing on devices": "Checking an app on real hardware.",
    "App store publishing": "Releasing an app to users.",
    "Programming (C# or C++)": "The languages used by most game engines.",
    "Game engine (Unity)": "Scenes, physics, scripts and builds.",
    "Maths for games": "Vectors, transforms and collisions.",
    "2D/3D art basics": "Working with assets, lighting and cameras.",
    "Performance optimisation": "Keeping frame rates smooth.",
    "Electronics fundamentals": "Voltage, current, resistors and signals.",
    "C programming": "The language closest to the hardware.",
    "Microcontrollers (Arduino/STM32)": "Programming small computers that control devices.",
    "Circuit debugging": "Using meters and logic analysers to find faults.",
    "RTOS basics": "Real-time scheduling for time-critical devices.",
    "Anatomy & physiology": "How the body is built and how it works.",
    "Patient care": "Safe, respectful, person-centred care.",
    "Medication safety": "Right drug, dose, route and time.",
    "Clinical documentation": "Accurate records of care.",
    "Therapeutic communication": "Listening and explaining with empathy.",
    "Emergency response": "Acting calmly and correctly in a crisis.",
    "Pharmacology": "How medicines work in the body.",
    "Pharmaceutical calculations": "Exact dose and dilution calculations.",
    "Drug interactions": "Recognising dangerous combinations.",
    "Patient counselling": "Helping patients use medicines correctly.",
    "Pharmacy regulation": "Legal and ethical rules for medicines.",
    "Communication": "Clear speaking, writing and listening.",
    "Assessment & diagnosis": "Finding the cause of a problem.",
    "Exercise prescription": "Designing safe, progressive exercise.",
    "Manual therapy": "Hands-on techniques for pain and mobility.",
    "Patient communication": "Explaining and motivating patients.",
    "Lab safety": "Handling biological material safely.",
    "Sample handling": "Collecting, labelling and storing samples.",
    "Haematology & microbiology": "Blood and microorganism testing.",
    "Lab instrumentation": "Operating and maintaining analysers.",
    "Quality control": "Keeping results accurate and consistent.",
    "Result reporting": "Writing results clinicians can act on.",
    "Epidemiology basics": "How disease spreads through populations.",
    "Health promotion": "Campaigns that change behaviour.",
    "Data analysis": "Turning collected data into evidence.",
    "Policy & planning": "Turning evidence into programmes.",
    "Community communication": "Reaching people where they are.",
    "Structural analysis": "Making sure structures carry their loads.",
    "CAD (AutoCAD)": "Drawing and sharing engineering designs.",
    "Materials & concrete": "Choosing materials that will not fail.",
    "Surveying": "Measuring ground accurately.",
    "Project management": "Delivering on time and on budget.",
    "Site safety": "Working safely in construction.",
    "Thermodynamics": "Heat, energy and efficiency.",
    "CAD (SolidWorks)": "Modelling parts and assemblies in 3D.",
    "Manufacturing processes": "How designs become products.",
    "Materials science": "Strength, weight and cost trade-offs.",
    "Machine design": "Components that work together reliably.",
    "Circuit theory": "Voltage, current, impedance and analysis.",
    "Electronics": "Components, signals and circuit behaviour.",
    "Power systems": "Generation, distribution and safety.",
    "CAD & simulation": "Testing designs before building them.",
    "Safety standards": "Electrical codes and safe practice.",
    "Troubleshooting": "Finding faults quickly and safely.",
    "Typography": "Choosing and setting type well.",
    "Adobe Illustrator": "Vector drawing and logo work.",
    "Colour & composition": "Layout, contrast and visual hierarchy.",
    "Branding": "Keeping a consistent visual identity.",
    "Client communication": "Understanding and presenting to a client.",
    "Portfolio building": "Showing your best work convincingly.",
    "Writing & editing": "Clear, accurate, well-structured writing.",
    "Research": "Finding and checking reliable sources.",
    "Storytelling": "Structure that keeps readers engaged.",
    "SEO basics": "Writing that search engines can find.",
    "Deadline management": "Delivering on schedule.",
    "Marketing fundamentals": "Audience, message, channel and offer.",
    "SEO & content": "Earning organic traffic over time.",
    "Social media advertising": "Paid campaigns that reach the right people.",
    "Analytics": "Measuring what a campaign actually did.",
    "Copywriting": "Words that persuade without misleading.",
    "Budgeting": "Spending that returns more than it costs.",
    "Financial modelling": "Forecasts built in a spreadsheet.",
    "Accounting basics": "Reading profit, loss and balance sheets.",
    "Excel": "The daily tool of finance work.",
    "Valuation": "Deciding what an asset is worth.",
    "Reporting": "Presenting numbers clearly.",
    "Recruitment": "Hiring the right people fairly.",
    "Employment law basics": "The rules that protect employers and staff.",
    "HR systems": "Records and processes on software.",
    "Conflict resolution": "Handling disputes fairly.",
    "Organisational planning": "Connecting people to business goals.",
    "News writing": "Fast, accurate, readable reporting.",
    "Interviewing": "Questions that produce real answers.",
    "Research & fact-checking": "Verifying before publishing.",
    "Media ethics": "Accuracy, fairness and consent.",
    "Digital publishing": "Getting stories online correctly.",
    "Photography basics": "Images that support a story.",
    "Video editing (Premiere Pro)": "Cutting, sound and colour.",
    "Story structure": "Editing as storytelling.",
    "Colour & audio basics": "Making footage feel finished.",
    "Motion graphics": "Titles and animated graphics.",
    "Client feedback": "Working through revisions professionally.",
    "Research methods": "Good questions and fair tests.",
    "Scientific writing": "Reporting findings clearly.",
    "Lab techniques": "Accurate hands-on experimental work.",
    "Critical reading": "Judging existing research.",
    "Grant writing": "Winning funding for research.",
    "Molecular biology": "DNA, RNA and proteins in the lab.",
    "Bioinformatics basics": "Analysing biological data with software.",
    "Quality & safety": "Regulated, reproducible lab work.",
    "Subject knowledge": "Deep understanding of what you teach.",
    "Lesson planning": "Structuring learning step by step.",
    "Classroom management": "A calm room where learning happens.",
    "Assessment & feedback": "Measuring and improving learning.",
    "Active listening": "Hearing what a student really means.",
    "Career guidance": "Explaining study and career options accurately.",
    "Student assessment": "Understanding needs and strengths.",
    "Ethics & confidentiality": "Trust, privacy and boundaries.",
    "Referral & support": "Knowing when to involve others.",
}

CAREER_DATA = [
    {
        "title": "Software Developer",
        "summary": "Turns ideas into working software, one feature at a time.",
        "description": (
            "Software developers design, build and maintain the programs people use every day, "
            "from web applications to internal tools. The work mixes problem solving, writing "
            "code, testing and working with a team to deliver something that actually runs."
        ),
        "tasks": (
            "- Discuss requirements with users or a product owner\n"
            "- Write and review code for new features\n"
            "- Test, debug and fix defects\n"
            "- Deploy releases and monitor them\n"
            "- Document and improve existing systems"
        ),
        "tools": "Python, JavaScript, Django, Git, VS Code, PostgreSQL",
        "fields": ["Software Development", "Web & Mobile Development"],
        "interests": {
            "Programming": 5, "Problem solving": 5, "Data & numbers": 3,
            "Science & research": 2, "Design": 2,
        },
        "skills": [
            ("Programming fundamentals (Python)", 85, "Everything else builds on this."),
            ("Problem solving & algorithms", 80, "Practice small problems every week."),
            ("Git & version control", 70, "Needed to work on real projects and in a team."),
            ("Databases & SQL", 70, "Most applications store their data in a database."),
            ("Testing & debugging", 75, "Keeps your projects reliable as they grow."),
            ("Web framework (Django)", 65, "Turns your Python skills into a real web app."),
        ],
    },
    {
        "title": "Data Analyst",
        "summary": "Finds the story hidden inside business data.",
        "description": (
            "Data analysts collect, clean and interpret data so that decisions are based on "
            "evidence instead of guesses. They build reports and dashboards and explain what "
            "the numbers mean to people who are not analysts."
        ),
        "tasks": (
            "- Collect and clean data from several sources\n"
            "- Write SQL queries to answer business questions\n"
            "- Build charts and dashboards\n"
            "- Explain findings to managers\n"
            "- Track the effect of decisions over time"
        ),
        "tools": "Excel, SQL, Python, Power BI, Tableau",
        "fields": ["AI & Data Science"],
        "interests": {
            "Data & numbers": 5, "Problem solving": 4, "Business": 3,
            "Communication": 3, "Programming": 3,
        },
        "skills": [
            ("Spreadsheets (Excel)", 80, "The fastest way to explore a new dataset."),
            ("SQL", 85, "Most company data lives in databases."),
            ("Statistics", 75, "Tells you whether a pattern is real."),
            ("Data visualisation", 80, "Turns numbers into decisions."),
            ("Python for data analysis", 60, "Automates repeated analysis."),
            ("Business communication", 65, "An insight nobody understands changes nothing."),
        ],
    },
    {
        "title": "Cybersecurity Analyst",
        "summary": "Defends systems and investigates attacks.",
        "description": (
            "Cybersecurity analysts monitor networks and systems for threats, respond to "
            "incidents and close the weaknesses attackers rely on. It is a defensive role that "
            "needs curiosity, patience and clear reporting."
        ),
        "tasks": (
            "- Monitor alerts and logs for suspicious activity\n"
            "- Investigate and contain security incidents\n"
            "- Run vulnerability scans and track fixes\n"
            "- Apply security policies and patches\n"
            "- Report risk to management"
        ),
        "tools": "Wireshark, Nmap, Splunk, Linux, Python",
        "fields": ["Cybersecurity", "Networking & Cloud"],
        "interests": {
            "Security": 5, "Problem solving": 5, "Programming": 3, "Data & numbers": 3,
        },
        "skills": [
            ("Networking fundamentals", 80, "You cannot defend a network you do not understand."),
            ("Linux basics", 75, "Most servers and security tools run on Linux."),
            ("Security fundamentals", 85, "Threats, controls and risk."),
            ("Scripting (Python)", 65, "Automates checks and triage."),
            ("Incident response", 70, "Guides what to do when something goes wrong."),
            ("Security communication", 60, "Findings must reach the people who can act."),
        ],
    },
    {
        "title": "Cloud & DevOps Engineer",
        "summary": "Keeps applications running and deployments automatic.",
        "description": (
            "Cloud and DevOps engineers connect development and operations. They build the "
            "pipelines that test and ship code, run the servers and containers it lands on, and "
            "make sure the whole system can be rebuilt quickly."
        ),
        "tasks": (
            "- Maintain build and deployment pipelines\n"
            "- Containerise and deploy applications\n"
            "- Monitor uptime, cost and performance\n"
            "- Manage servers, DNS and certificates\n"
            "- Automate repetitive operational work"
        ),
        "tools": "Linux, Docker, Jenkins, AWS, Git, Nginx",
        "fields": ["Networking & Cloud", "Software Development"],
        "interests": {
            "Problem solving": 5, "Programming": 4, "Security": 3, "Data & numbers": 2,
        },
        "skills": [
            ("Linux basics", 80, "Servers, containers and pipelines all run on Linux."),
            ("Networking fundamentals", 75, "Ports, DNS and firewalls cause most outages."),
            ("Git & version control", 75, "Every pipeline starts from the repository."),
            ("Docker", 80, "Packages the app so it runs the same everywhere."),
            ("CI/CD with Jenkins", 75, "Automates testing and deployment."),
            ("Cloud fundamentals (AWS)", 70, "Hosts the running application."),
        ],
    },
    {
        "title": "Mobile App Developer",
        "summary": "Builds the apps people carry in their pockets.",
        "description": (
            "Mobile developers create apps for Android and iOS, from the interface to the data "
            "behind it. They care about small screens, slow networks, battery life and a store "
            "review process that will reject a careless release."
        ),
        "tasks": (
            "- Build screens that feel natural to touch\n"
            "- Connect the app to online services\n"
            "- Test on real phones and fix crashes\n"
            "- Prepare store listings and releases\n"
            "- Respond to reviews and bug reports"
        ),
        "tools": "Flutter, Kotlin, Swift, Firebase, Git",
        "fields": ["Web & Mobile Development", "Software Development"],
        "interests": {
            "Programming": 5, "Design": 4, "Problem solving": 4, "Communication": 2,
        },
        "skills": [
            ("Programming fundamentals", 80, "The shared base for every mobile platform."),
            ("Mobile UI design", 65, "Small screens need clear, touch-friendly layouts."),
            ("Working with APIs", 70, "Most apps read and write data online."),
            ("Git & version control", 65, "Tracks changes while you experiment."),
            ("Testing on devices", 65, "Emulators miss real-world problems."),
            ("App store publishing", 50, "How an app actually reaches users."),
        ],
    },
    {
        "title": "Game Developer",
        "summary": "Designs and builds playable worlds.",
        "description": (
            "Game developers combine programming, design and maths to build interactive "
            "experiences. The role is creative but technical: a game must run smoothly, feel "
            "fair and stay fun after hundreds of hours of playtesting."
        ),
        "tasks": (
            "- Prototype gameplay ideas quickly\n"
            "- Write gameplay and UI code\n"
            "- Build levels and tune difficulty\n"
            "- Profile and fix performance problems\n"
            "- Playtest and act on feedback"
        ),
        "tools": "Unity, C#, Blender, Git, Audacity",
        "fields": ["Game Development", "Software Development"],
        "interests": {
            "Programming": 5, "Design": 4, "Problem solving": 4, "Communication": 2,
        },
        "skills": [
            ("Programming (C# or C++)", 80, "Game logic, physics and tools are code."),
            ("Game engine (Unity)", 80, "The standard way to build and test a game."),
            ("Maths for games", 70, "Movement, collisions and cameras are maths."),
            ("2D/3D art basics", 55, "Helps you communicate with artists."),
            ("Git & version control", 60, "Game projects grow quickly."),
            ("Performance optimisation", 65, "Games must stay smooth on modest hardware."),
        ],
    },
    {
        "title": "Embedded Systems Engineer",
        "summary": "Writes the software inside physical devices.",
        "description": (
            "Embedded engineers program the small computers inside cars, medical devices, "
            "sensors and home appliances. The work sits close to hardware, where timing, power "
            "and reliability matter more than in ordinary software."
        ),
        "tasks": (
            "- Write firmware for microcontrollers\n"
            "- Read schematics and datasheets\n"
            "- Debug circuits with meters and analysers\n"
            "- Test devices in real environments\n"
            "- Optimise for power, memory and timing"
        ),
        "tools": "C, Arduino, STM32CubeIDE, oscilloscope, Git",
        "fields": ["Embedded Systems & IoT"],
        "interests": {
            "Problem solving": 5, "Hands-on building": 4, "Programming": 3,
            "Science & research": 3,
        },
        "skills": [
            ("Electronics fundamentals", 80, "Circuits are the base of every device."),
            ("C programming", 85, "The main language for microcontrollers."),
            ("Microcontrollers (Arduino/STM32)", 80, "Where code meets the physical world."),
            ("Circuit debugging", 75, "Meters and analysers find real faults."),
            ("RTOS basics", 55, "Needed for timing-critical devices."),
            ("Git & version control", 50, "Keeps firmware versions under control."),
        ],
    },
    {
        "title": "Registered Nurse",
        "summary": "Provides front-line care to patients every day.",
        "description": (
            "Nurses assess patients, give treatment and support families through difficult "
            "moments. It is a demanding, respected role built on clinical knowledge, careful "
            "observation and calm communication."
        ),
        "tasks": (
            "- Assess and monitor patients\n"
            "- Give medication and treatment safely\n"
            "- Record care accurately\n"
            "- Explain procedures to patients and families\n"
            "- Respond to emergencies with the team"
        ),
        "tools": "Patient monitors, medical records, clinical guidelines",
        "fields": ["Nursing"],
        "interests": {
            "Helping people": 5, "Health & the human body": 5,
            "Communication": 4, "Teaching": 3,
        },
        "skills": [
            ("Anatomy & physiology", 80, "You need to understand the body to care for it."),
            ("Patient care", 90, "The core of the role, learned in supervised practice."),
            ("Medication safety", 80, "Errors here harm patients."),
            ("Clinical documentation", 70, "Accurate records protect patients and staff."),
            ("Therapeutic communication", 85, "Patients need clear, kind explanations."),
            ("Emergency response", 75, "You must act calmly when things go wrong."),
        ],
    },
    {
        "title": "Pharmacist",
        "summary": "Makes sure medicines are safe and used correctly.",
        "description": (
            "Pharmacists prepare and dispense medicines, check for interactions and advise "
            "patients and doctors. Accuracy and communication matter equally: the right drug at "
            "the wrong dose is still a serious error."
        ),
        "tasks": (
            "- Check prescriptions and doses\n"
            "- Dispense and label medicines\n"
            "- Advise patients on correct use\n"
            "- Monitor for interactions and side effects\n"
            "- Manage stock and legal records"
        ),
        "tools": "Dispensing software, drug references, calculators",
        "fields": ["Pharmacy"],
        "interests": {
            "Health & the human body": 5, "Science & research": 4,
            "Helping people": 4, "Communication": 3,
        },
        "skills": [
            ("Pharmacology", 85, "How drugs work and their side effects."),
            ("Pharmaceutical calculations", 85, "Doses must be exact."),
            ("Drug interactions", 80, "Prevents dangerous combinations."),
            ("Patient counselling", 75, "People need to use medicines correctly."),
            ("Pharmacy regulation", 60, "Legal rules around medicines."),
            ("Communication", 70, "Explaining complex advice simply."),
        ],
    },
    {
        "title": "Physiotherapist",
        "summary": "Helps people recover movement and manage pain.",
        "description": (
            "Physiotherapists assess movement problems and build treatment plans based on "
            "exercise, manual therapy and education. Progress depends on the patient doing the "
            "work between sessions, so coaching is part of the job."
        ),
        "tasks": (
            "- Assess movement and strength\n"
            "- Design exercise programmes\n"
            "- Provide hands-on treatment\n"
            "- Track recovery over time\n"
            "- Educate patients and families"
        ),
        "tools": "Treatment tables, resistance bands, assessment forms",
        "fields": ["Physiotherapy"],
        "interests": {
            "Helping people": 5, "Health & the human body": 5,
            "Hands-on building": 3, "Teaching": 3,
        },
        "skills": [
            ("Anatomy & physiology", 85, "Movement problems start with structure."),
            ("Assessment & diagnosis", 80, "Find the cause before treating it."),
            ("Exercise prescription", 80, "The main tool for recovery."),
            ("Manual therapy", 75, "Hands-on techniques for pain and mobility."),
            ("Patient communication", 80, "Recovery depends on patient commitment."),
            ("Clinical documentation", 65, "Tracks progress and protects you professionally."),
        ],
    },
    {
        "title": "Medical Laboratory Scientist",
        "summary": "Runs the tests that doctors rely on.",
        "description": (
            "Medical laboratory scientists analyse blood, tissue and other samples to help "
            "diagnose and monitor disease. Precision, safety and quality control are central: a "
            "wrong result can lead to a wrong treatment."
        ),
        "tasks": (
            "- Collect and prepare samples\n"
            "- Run haematology and microbiology tests\n"
            "- Operate and maintain analysers\n"
            "- Check quality control results\n"
            "- Report findings to clinicians"
        ),
        "tools": "Microscopes, analysers, centrifuges, lab software",
        "fields": ["Medical Laboratory Sciences"],
        "interests": {
            "Science & research": 5, "Health & the human body": 4,
            "Data & numbers": 3, "Problem solving": 3,
        },
        "skills": [
            ("Lab safety", 80, "Biological samples carry real risk."),
            ("Sample handling", 85, "Bad samples produce wrong results."),
            ("Haematology & microbiology", 80, "The core tests you will run."),
            ("Lab instrumentation", 75, "Analysers need correct operation and care."),
            ("Quality control", 70, "Results must be trustworthy."),
            ("Result reporting", 65, "Clinicians act on what you write."),
        ],
    },
    {
        "title": "Public Health Officer",
        "summary": "Prevents disease across whole communities.",
        "description": (
            "Public health officers plan and run programmes that keep populations healthy: "
            "vaccination drives, sanitation campaigns, screening and health education. The work "
            "combines data, policy and communication."
        ),
        "tasks": (
            "- Track health trends in a community\n"
            "- Plan prevention programmes\n"
            "- Run health education campaigns\n"
            "- Coordinate with clinics and schools\n"
            "- Report on programme impact"
        ),
        "tools": "Survey tools, spreadsheets, health information systems",
        "fields": ["Public Health"],
        "interests": {
            "Helping people": 5, "Health & the human body": 4,
            "Communication": 4, "Data & numbers": 3,
        },
        "skills": [
            ("Epidemiology basics", 75, "How disease spreads through populations."),
            ("Health promotion", 80, "Changing behaviour needs clear campaigns."),
            ("Data analysis", 65, "Programmes are planned from evidence."),
            ("Policy & planning", 65, "Turns evidence into action."),
            ("Community communication", 80, "Reaching people where they are."),
        ],
    },
    {
        "title": "Civil Engineer",
        "summary": "Designs the structures and systems a city runs on.",
        "description": (
            "Civil engineers design roads, bridges, water systems and buildings. Every design "
            "must carry its loads safely, stay within budget and survive decades of use, which "
            "makes calculation and documentation central to the work."
        ),
        "tasks": (
            "- Analyse loads and design structures\n"
            "- Produce and review drawings\n"
            "- Survey sites and check ground conditions\n"
            "- Supervise construction quality\n"
            "- Manage schedules, budgets and safety"
        ),
        "tools": "AutoCAD, STAAD Pro, surveying equipment, spreadsheets",
        "fields": ["Civil Engineering"],
        "interests": {
            "Problem solving": 4, "Hands-on building": 4,
            "Science & research": 3, "Data & numbers": 3,
        },
        "skills": [
            ("Structural analysis", 85, "Structures must safely carry loads."),
            ("CAD (AutoCAD)", 80, "Every design is drawn and shared."),
            ("Materials & concrete", 75, "The right material prevents failure."),
            ("Surveying", 65, "Projects start from accurate ground data."),
            ("Project management", 65, "Sites run on schedules and budgets."),
            ("Site safety", 70, "Construction is a high-risk environment."),
        ],
    },
    {
        "title": "Mechanical Engineer",
        "summary": "Designs the machines and products we depend on.",
        "description": (
            "Mechanical engineers work on everything that moves: engines, pumps, production "
            "lines and consumer products. They combine physics, materials and manufacturing "
            "knowledge to make designs that are strong, efficient and buildable."
        ),
        "tasks": (
            "- Model parts and assemblies in 3D\n"
            "- Calculate forces, heat and efficiency\n"
            "- Select materials and tolerances\n"
            "- Test prototypes and refine designs\n"
            "- Work with production teams"
        ),
        "tools": "SolidWorks, AutoCAD, MATLAB, workshop equipment",
        "fields": ["Mechanical Engineering"],
        "interests": {
            "Hands-on building": 4, "Problem solving": 4,
            "Science & research": 3, "Data & numbers": 2,
        },
        "skills": [
            ("Thermodynamics", 80, "Energy and heat drive machine design."),
            ("CAD (SolidWorks)", 80, "Designs are modelled before they are made."),
            ("Manufacturing processes", 70, "Designs must be buildable."),
            ("Materials science", 70, "Strength, weight and cost trade-offs."),
            ("Machine design", 75, "Components that work together reliably."),
            ("Project management", 60, "Delivering on time and budget."),
        ],
    },
    {
        "title": "Electrical Engineer",
        "summary": "Designs the systems that carry and control power.",
        "description": (
            "Electrical engineers design power systems, electronics and control equipment. "
            "Safety is built into every decision, and faults must be found quickly before they "
            "become dangerous."
        ),
        "tasks": (
            "- Design and simulate circuits\n"
            "- Specify components and protection\n"
            "- Test equipment and diagnose faults\n"
            "- Follow electrical safety standards\n"
            "- Document designs and maintenance"
        ),
        "tools": "Multimeter, oscilloscope, MATLAB, AutoCAD Electrical",
        "fields": ["Electrical Engineering"],
        "interests": {
            "Problem solving": 4, "Hands-on building": 4,
            "Science & research": 3, "Programming": 2,
        },
        "skills": [
            ("Circuit theory", 85, "The foundation for every electrical system."),
            ("Electronics", 75, "Components and signal behaviour."),
            ("Power systems", 70, "Generation, distribution and safety."),
            ("CAD & simulation", 65, "Test designs before building them."),
            ("Safety standards", 70, "Electrical work is regulated for good reason."),
            ("Troubleshooting", 75, "Faults must be found quickly and safely."),
        ],
    },
    {
        "title": "Graphic Designer",
        "summary": "Turns ideas into clear, memorable visuals.",
        "description": (
            "Graphic designers create logos, layouts, packaging and digital interfaces. Good "
            "design solves a communication problem: it has to be readable, consistent with the "
            "brand and appropriate for its audience."
        ),
        "tasks": (
            "- Understand the client's message and audience\n"
            "- Sketch and refine layouts\n"
            "- Produce print and digital artwork\n"
            "- Prepare files for production\n"
            "- Present and revise designs"
        ),
        "tools": "Adobe Illustrator, Photoshop, Figma, InDesign",
        "fields": ["Graphic Design"],
        "interests": {
            "Design": 5, "Communication": 3, "Business": 2, "Teaching": 2,
        },
        "skills": [
            ("Typography", 80, "Type carries most of the message."),
            ("Adobe Illustrator", 80, "The industry-standard vector tool."),
            ("Colour & composition", 85, "What makes a design readable and balanced."),
            ("Branding", 70, "Design must fit a consistent identity."),
            ("Client communication", 75, "Design solves someone else's problem."),
            ("Portfolio building", 65, "Your work is your proof of skill."),
        ],
    },
    {
        "title": "Content Writer",
        "summary": "Writes words that inform, persuade and get found.",
        "description": (
            "Content writers produce articles, website copy, newsletters and product text. The "
            "job is equal parts research, structure and editing, with deadlines that rarely "
            "move."
        ),
        "tasks": (
            "- Research topics and audiences\n"
            "- Draft and edit articles and web copy\n"
            "- Adapt tone for different brands\n"
            "- Optimise content for search\n"
            "- Meet publishing deadlines"
        ),
        "tools": "Google Docs, WordPress, Grammarly, SEO tools",
        "fields": ["Creative Writing"],
        "interests": {
            "Communication": 5, "Teaching": 3, "Design": 2, "Science & research": 2,
        },
        "skills": [
            ("Writing & editing", 90, "Clear writing is the whole job."),
            ("Research", 75, "Accurate content needs reliable sources."),
            ("Storytelling", 80, "Structure keeps readers engaged."),
            ("SEO basics", 65, "Good writing must also be found."),
            ("Deadline management", 65, "Publishing runs on schedules."),
        ],
    },
    {
        "title": "Digital Marketer",
        "summary": "Grows an audience and turns attention into customers.",
        "description": (
            "Digital marketers plan campaigns across search, social and email, then measure "
            "what worked. The role blends creativity with analytics: a campaign that feels "
            "great but does not convert is still a failure."
        ),
        "tasks": (
            "- Plan campaigns for a target audience\n"
            "- Write ads, posts and landing pages\n"
            "- Run and optimise paid campaigns\n"
            "- Track traffic, leads and conversions\n"
            "- Report results and adjust spend"
        ),
        "tools": "Google Analytics, Meta Ads, Mailchimp, Canva",
        "fields": ["Marketing"],
        "interests": {
            "Communication": 5, "Business": 4, "Data & numbers": 3, "Design": 3,
        },
        "skills": [
            ("Marketing fundamentals", 80, "Audience, message, channel and offer."),
            ("SEO & content", 75, "Organic reach compounds over time."),
            ("Social media advertising", 75, "Paid reach is measurable."),
            ("Analytics", 70, "You cannot improve what you do not measure."),
            ("Copywriting", 75, "Words drive clicks and conversions."),
            ("Budgeting", 60, "Spend must return more than it costs."),
        ],
    },
    {
        "title": "Financial Analyst",
        "summary": "Explains what the numbers mean for a business.",
        "description": (
            "Financial analysts build models, review performance and value investments. They "
            "translate spreadsheets into decisions for managers and investors, so both accuracy "
            "and clear explanation matter."
        ),
        "tasks": (
            "- Build and maintain financial models\n"
            "- Analyse statements and performance\n"
            "- Prepare reports for management\n"
            "- Compare investments and scenarios\n"
            "- Track budgets and forecasts"
        ),
        "tools": "Excel, Power BI, accounting software, SQL",
        "fields": ["Finance"],
        "interests": {
            "Business": 5, "Data & numbers": 5,
            "Problem solving": 4, "Communication": 3,
        },
        "skills": [
            ("Financial modelling", 85, "Forecasts are built in spreadsheets."),
            ("Accounting basics", 80, "You must read the statements first."),
            ("Excel", 85, "The daily working tool."),
            ("Valuation", 75, "Deciding what something is worth."),
            ("Reporting", 75, "Analysis must be explained clearly."),
            ("Business communication", 70, "Numbers need a story."),
        ],
    },
    {
        "title": "HR Officer",
        "summary": "Hires, supports and develops an organisation's people.",
        "description": (
            "HR officers manage recruitment, records, workplace relations and staff "
            "development. The work is people-heavy and policy-driven, and it requires both "
            "empathy and fairness."
        ),
        "tasks": (
            "- Run recruitment and onboarding\n"
            "- Maintain staff records and contracts\n"
            "- Advise on policies and workplace issues\n"
            "- Support training and development\n"
            "- Handle disputes fairly"
        ),
        "tools": "HR software, spreadsheets, policy documents",
        "fields": ["Human Resources"],
        "interests": {
            "Helping people": 4, "Communication": 4, "Business": 3, "Teaching": 3,
        },
        "skills": [
            ("Recruitment", 80, "Hiring well is the core of the role."),
            ("Employment law basics", 65, "Protects the company and its people."),
            ("Communication", 85, "Every part of HR is conversation."),
            ("HR systems", 60, "Records and processes run on software."),
            ("Conflict resolution", 75, "Disputes must be handled fairly."),
            ("Organisational planning", 60, "Connects people to business goals."),
        ],
    },
    {
        "title": "Journalist",
        "summary": "Finds out what happened and reports it accurately.",
        "description": (
            "Journalists research, interview and publish stories that the public needs. Speed "
            "matters, but accuracy and ethics matter more: a single unchecked claim can damage "
            "people and end a career."
        ),
        "tasks": (
            "- Find and verify story leads\n"
            "- Interview sources and record notes\n"
            "- Write and edit news reports\n"
            "- Publish across web and social\n"
            "- Follow media law and ethics"
        ),
        "tools": "Recorder, camera, CMS, social media",
        "fields": ["Journalism"],
        "interests": {
            "Communication": 5, "Helping people": 3, "Teaching": 3, "Design": 2,
        },
        "skills": [
            ("News writing", 85, "Fast, accurate, readable reporting."),
            ("Interviewing", 80, "Good questions produce good stories."),
            ("Research & fact-checking", 85, "Being wrong ends trust."),
            ("Media ethics", 75, "Accuracy, fairness and consent."),
            ("Digital publishing", 65, "Stories are built and published online."),
            ("Photography basics", 55, "Visuals support reporting."),
        ],
    },
    {
        "title": "Video Editor",
        "summary": "Shapes raw footage into a story people finish watching.",
        "description": (
            "Video editors cut footage, balance sound and colour, and add graphics so that the "
            "final video holds attention. Most of the craft is judgement: what to keep, what to "
            "cut and where the story turns."
        ),
        "tasks": (
            "- Review and organise footage\n"
            "- Assemble a rough cut\n"
            "- Refine pacing, sound and colour\n"
            "- Add titles and graphics\n"
            "- Deliver files in the right formats"
        ),
        "tools": "Premiere Pro, After Effects, Audition, DaVinci Resolve",
        "fields": ["Digital Media"],
        "interests": {
            "Design": 4, "Communication": 4, "Programming": 2, "Hands-on building": 2,
        },
        "skills": [
            ("Video editing (Premiere Pro)", 85, "The main craft."),
            ("Story structure", 75, "Editing is storytelling."),
            ("Colour & audio basics", 70, "Quality is felt before it is noticed."),
            ("Motion graphics", 60, "Titles and effects add polish."),
            ("Client feedback", 70, "Revisions are part of the process."),
        ],
    },
    {
        "title": "Research Scientist",
        "summary": "Asks careful questions and tests them with evidence.",
        "description": (
            "Research scientists design experiments, analyse results and publish findings. The "
            "work rewards patience and honesty: a result only counts if someone else can "
            "reproduce it."
        ),
        "tasks": (
            "- Read current literature\n"
            "- Design and run experiments\n"
            "- Analyse data statistically\n"
            "- Write papers and reports\n"
            "- Present findings to peers"
        ),
        "tools": "Lab equipment, R or Python, reference manager, LaTeX",
        "fields": ["Science & Research"],
        "interests": {
            "Science & research": 5, "Data & numbers": 4,
            "Problem solving": 4, "Teaching": 3,
        },
        "skills": [
            ("Research methods", 85, "Good questions and fair tests."),
            ("Scientific writing", 80, "Findings must be published clearly."),
            ("Statistics", 75, "Separates signal from noise."),
            ("Lab techniques", 75, "Hands-on accuracy matters."),
            ("Critical reading", 80, "You must judge existing work."),
            ("Grant writing", 60, "Research needs funding."),
        ],
    },
    {
        "title": "Biotechnologist",
        "summary": "Uses living systems to make useful products.",
        "description": (
            "Biotechnologists work with cells, DNA and enzymes in areas from medicine to "
            "agriculture. The lab work is precise and regulated, and modern projects rely "
            "heavily on analysing large biological datasets."
        ),
        "tasks": (
            "- Run molecular biology experiments\n"
            "- Culture cells and prepare samples\n"
            "- Analyse sequencing and lab data\n"
            "- Follow quality and safety protocols\n"
            "- Document and report results"
        ),
        "tools": "PCR machines, microscopes, bioinformatics software",
        "fields": ["Biotechnology", "Science & Research"],
        "interests": {
            "Science & research": 5, "Hands-on building": 4,
            "Data & numbers": 3, "Health & the human body": 3,
        },
        "skills": [
            ("Molecular biology", 80, "The science behind the work."),
            ("Lab techniques", 85, "Precision at the bench."),
            ("Bioinformatics basics", 65, "Modern biology runs on data."),
            ("Quality & safety", 75, "Biological work is regulated."),
            ("Data analysis", 65, "Experiments produce data to interpret."),
        ],
    },
    {
        "title": "Secondary School Teacher",
        "summary": "Helps teenagers understand a subject and themselves.",
        "description": (
            "Secondary teachers plan lessons, explain difficult ideas and manage a classroom of "
            "very different learners. The best teachers know their subject deeply and can "
            "explain it several ways."
        ),
        "tasks": (
            "- Plan lessons and schemes of work\n"
            "- Teach classes and answer questions\n"
            "- Assess work and give feedback\n"
            "- Support students with different needs\n"
            "- Communicate with parents and staff"
        ),
        "tools": "Lesson plans, presentation software, assessment tools",
        "fields": ["Teaching"],
        "interests": {
            "Teaching": 5, "Communication": 5,
            "Helping people": 3, "Science & research": 2,
        },
        "skills": [
            ("Subject knowledge", 85, "You cannot teach what you do not know."),
            ("Lesson planning", 85, "Structure makes learning possible."),
            ("Classroom management", 80, "A calm room is where learning happens."),
            ("Assessment & feedback", 75, "Students improve with clear feedback."),
            ("Communication", 85, "Explanation is the job."),
        ],
    },
    {
        "title": "Education Counsellor",
        "summary": "Guides students through choices, setbacks and next steps.",
        "description": (
            "Education counsellors help students choose subjects and careers, manage stress and "
            "find support. The role depends on trust, careful listening and accurate knowledge "
            "of study and career options."
        ),
        "tasks": (
            "- Meet students individually\n"
            "- Explain study and career options\n"
            "- Help with applications and plans\n"
            "- Refer students to specialist support\n"
            "- Keep confidential records"
        ),
        "tools": "Career information resources, student records, referral directories",
        "fields": ["Counselling", "Teaching"],
        "interests": {
            "Helping people": 5, "Teaching": 4, "Communication": 5, "Business": 2,
        },
        "skills": [
            ("Active listening", 85, "Students need to feel heard."),
            ("Career guidance", 80, "Options must be explained accurately."),
            ("Student assessment", 70, "Needs and strengths must be understood."),
            ("Ethics & confidentiality", 75, "Trust depends on it."),
            ("Referral & support", 65, "Knowing when to involve others."),
        ],
    },
]

DEMO_USERNAME = "student"
DEMO_PASSWORD = "skillpath123"


class Command(BaseCommand):
    help = "Load the starter career catalogue and a demo student account."

    @transaction.atomic
    def handle(self, *args, **options):
        categories = {}
        fields = {}
        skills = {}
        interests = {}

        for data in CATEGORY_DATA:
            category, _ = MajorCategory.objects.update_or_create(
                slug=slugify(data["name"]),
                defaults={
                    "name": data["name"],
                    "description": data["description"],
                    "icon": data["icon"],
                },
            )
            categories[data["name"]] = category
            for field_name, field_description in data["fields"]:
                field, _ = CareerField.objects.update_or_create(
                    slug=slugify(field_name),
                    defaults={
                        "name": field_name,
                        "description": field_description,
                        "major_category": category,
                    },
                )
                fields[field_name] = field

        for name, description in SKILL_DATA.items():
            skill, _ = Skill.objects.update_or_create(
                slug=slugify(name), defaults={"name": name, "description": description}
            )
            skills[name] = skill

        for name, question, description in INTEREST_DATA:
            interest, _ = Interest.objects.update_or_create(
                slug=slugify(name),
                defaults={"name": name, "question": question, "description": description},
            )
            interests[name] = interest

        for data in CAREER_DATA:
            career, _ = Career.objects.update_or_create(
                slug=slugify(data["title"]),
                defaults={
                    "title": data["title"],
                    "summary": data["summary"],
                    "description": data["description"],
                    "typical_tasks": data["tasks"],
                    "tools": data["tools"],
                },
            )
            career.fields.set([fields[name] for name in data["fields"]])

            career.interest_links.all().delete()
            CareerInterest.objects.bulk_create(
                [
                    CareerInterest(
                        career=career, interest=interests[name], weight=weight
                    )
                    for name, weight in data["interests"].items()
                ]
            )

            career.skill_links.all().delete()
            CareerSkill.objects.bulk_create(
                [
                    CareerSkill(
                        career=career,
                        skill=skills[skill_name],
                        required_level=required,
                        priority=index + 1,
                        note=note,
                    )
                    for index, (skill_name, required, note) in enumerate(data["skills"])
                ]
            )

        student, created = User.objects.get_or_create(
            username=DEMO_USERNAME,
            defaults={"email": "student@example.com", "first_name": "Demo"},
        )
        if created:
            student.set_password(DEMO_PASSWORD)
            student.save()
        profile_for(student)

        self.stdout.write(
            self.style.SUCCESS(
                f"Catalogue ready: {MajorCategory.objects.count()} categories, "
                f"{CareerField.objects.count()} fields, {Career.objects.count()} careers, "
                f"{Interest.objects.count()} interest statements, "
                f"{Skill.objects.count()} skills."
            )
        )
        self.stdout.write(
            f"Demo student: {DEMO_USERNAME} / {DEMO_PASSWORD} "
            "(change or delete this account before a real deployment)."
        )

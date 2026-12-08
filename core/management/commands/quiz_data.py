"""The scenario-based interest quiz used by SkillPath.

Each answer choice carries points towards one or more interest areas and work
styles. Points are 1-5 and are deliberately explicit, so a teacher or examiner
can read this file and see exactly why an answer points somewhere.

Interest areas link to the existing catalogue by category slug and to the
existing interest statements by interest slug. Nothing here invents a career.
"""

QUIZ_AREAS = [
    {
        "slug": "technology-computing",
        "name": "Technology & Computing",
        "icon": "💻",
        "order": 1,
        "description": "Software, apps, data, networks and how computers work.",
        "categories": ["computer-science-it", "artificial-intelligence-data-science"],
        "interests": ["programming", "problem-solving", "data-numbers"],
    },
    {
        "slug": "science-research",
        "name": "Science & Research",
        "icon": "🔬",
        "order": 2,
        "description": "Experiments, evidence, nature, numbers and discovery.",
        "categories": ["natural-sciences", "mathematics-statistics"],
        "interests": [
            "science-research",
            "biology",
            "chemistry",
            "physics",
            "mathematics",
        ],
    },
    {
        "slug": "medicine-healthcare",
        "name": "Medicine & Healthcare",
        "icon": "🩺",
        "order": 3,
        "description": "The human body, treatment, care and helping people feel better.",
        "categories": ["medical-healthcare"],
        "interests": [
            "health-the-human-body",
            "helping-people",
            "biology",
            "animals-veterinary-care",
        ],
    },
    {
        "slug": "business-entrepreneurship",
        "name": "Business & Entrepreneurship",
        "icon": "💼",
        "order": 4,
        "description": "Selling, organising, leading teams and building something new.",
        "categories": ["business-management"],
        "interests": ["business", "entrepreneurship", "communication"],
    },
    {
        "slug": "finance-accounting",
        "name": "Finance & Accounting",
        "icon": "📊",
        "order": 5,
        "description": "Budgets, money, markets, numbers and financial decisions.",
        "categories": ["finance-banking-accounting"],
        "interests": ["finance-investing", "data-numbers", "mathematics"],
    },
    {
        "slug": "arts-creative",
        "name": "Arts & Creative Work",
        "icon": "🎨",
        "order": 6,
        "description": "Art, music, performance, fashion and making things of your own.",
        "categories": ["arts-fine-arts", "fashion-beauty-industry"],
        "interests": [
            "visual-arts",
            "music-performance",
            "writing-storytelling",
            "fashion-style",
        ],
    },
    {
        "slug": "design-media",
        "name": "Design & Media",
        "icon": "🖌️",
        "order": 7,
        "description": "Designing how things look, work and communicate.",
        "categories": ["design-creative-industries"],
        "interests": ["design", "visual-arts", "social-media-content"],
    },
    {
        "slug": "journalism-communication",
        "name": "Journalism & Communication",
        "icon": "📰",
        "order": 8,
        "description": "Writing, reporting, film, stories and speaking to audiences.",
        "categories": ["media-journalism-communication"],
        "interests": [
            "communication",
            "writing-storytelling",
            "social-media-content",
            "film-video",
        ],
    },
    {
        "slug": "education-teaching",
        "name": "Education & Teaching",
        "icon": "📚",
        "order": 9,
        "description": "Explaining, training, supporting and helping others learn.",
        "categories": ["education-teaching"],
        "interests": ["teaching", "helping-people", "psychology-behaviour"],
    },
    {
        "slug": "law-social-sciences",
        "name": "Law & Social Sciences",
        "icon": "⚖️",
        "order": 10,
        "description": "Rules, rights, fairness, people and how society works.",
        "categories": ["law-legal-studies", "social-sciences-psychology"],
        "interests": ["law-justice", "psychology-behaviour", "public-service"],
    },
    {
        "slug": "engineering-practical",
        "name": "Engineering & Practical Problem-Solving",
        "icon": "🛠️",
        "order": 11,
        "description": "Building, repairing, machines, structures and hands-on fixes.",
        "categories": [
            "engineering-technology",
            "architecture-construction",
            "skilled-trades-technical-professions",
            "aviation-aerospace",
        ],
        "interests": [
            "machines-tools",
            "hands-on-building",
            "buildings-construction",
            "problem-solving",
            "physics",
        ],
    },
    {
        "slug": "agriculture-environment",
        "name": "Agriculture & Environment",
        "icon": "🌱",
        "order": 12,
        "description": "Farming, food, animals, nature and protecting the planet.",
        "categories": ["agriculture-agricultural-sciences", "environment-sustainability"],
        "interests": [
            "agriculture-food",
            "nature-environment",
            "animals-veterinary-care",
        ],
    },
    {
        "slug": "government-public-admin",
        "name": "Government & Public Administration",
        "icon": "🏛️",
        "order": 13,
        "description": "Public services, policy, community decisions and public safety.",
        "categories": [
            "government-public-administration",
            "defence-public-safety",
        ],
        "interests": ["public-service", "law-justice", "security"],
    },
    {
        "slug": "sports-physical-education",
        "name": "Sports & Physical Education",
        "icon": "🏅",
        "order": 14,
        "description": "Sport, training, fitness, coaching and physical performance.",
        "categories": ["sports-physical-education"],
        "interests": ["sport-fitness", "helping-people"],
    },
    {
        "slug": "hospitality-tourism",
        "name": "Hospitality & Tourism",
        "icon": "🧳",
        "order": 15,
        "description": "Hotels, travel, food, events and looking after guests.",
        "categories": ["hospitality-tourism-travel"],
        "interests": [
            "travel-hospitality",
            "food-cooking",
            "communication",
            "business",
        ],
    },
]

QUIZ_STYLES = [
    {
        "slug": "practical",
        "name": "Practical",
        "order": 1,
        "description": "You like doing, building, fixing and seeing a real result.",
    },
    {
        "slug": "creative",
        "name": "Creative",
        "order": 2,
        "description": "You like ideas, expression and making something new.",
    },
    {
        "slug": "analytical",
        "name": "Analytical",
        "order": 3,
        "description": "You like numbers, logic and working things out step by step.",
    },
    {
        "slug": "technical",
        "name": "Technical",
        "order": 4,
        "description": "You like systems, tools and understanding how things work.",
    },
    {
        "slug": "communication",
        "name": "Communication",
        "order": 5,
        "description": "You like explaining, writing, speaking and sharing ideas.",
    },
    {
        "slug": "research",
        "name": "Research",
        "order": 6,
        "description": "You like asking why, testing ideas and finding evidence.",
    },
    {
        "slug": "people-focused",
        "name": "People-focused",
        "order": 7,
        "description": "You like helping, teaching, listening and working with people.",
    },
]

QUIZ_QUESTIONS = [
    {
        "slug": "group-project",
        "order": 1,
        "prompt": "Your group project is behind schedule. Which job do you take first?",
        "help_text": "Pick the one you would actually enjoy most, not the one that sounds most impressive.",
        "options": [
            {
                "text": "Keep the budget, dates and task list in order.",
                "areas": {"business-entrepreneurship": 2, "finance-accounting": 4},
                "styles": {"analytical": 4},
            },
            {
                "text": "Talk to the group, find out what is wrong and keep everyone calm.",
                "areas": {"education-teaching": 3, "government-public-admin": 2},
                "styles": {"people-focused": 5, "communication": 4},
            },
            {
                "text": "Build the missing part of the project yourself.",
                "areas": {"engineering-practical": 4, "technology-computing": 3},
                "styles": {"practical": 5, "technical": 4},
            },
            {
                "text": "Make the slides and poster clear and attractive.",
                "areas": {"design-media": 5, "arts-creative": 2},
                "styles": {"creative": 5},
            },
        ],
    },
    {
        "slug": "free-afternoon",
        "order": 2,
        "prompt": "You have a free afternoon and no homework. What sounds most fun?",
        "help_text": "",
        "options": [
            {
                "text": "Try a small coding challenge or build a simple app.",
                "areas": {"technology-computing": 5},
                "styles": {"technical": 4, "analytical": 3},
            },
            {
                "text": "Visit a market and ask traders how they run their business.",
                "areas": {"business-entrepreneurship": 5},
                "styles": {"communication": 2, "people-focused": 2},
            },
            {
                "text": "Draw, paint or make a short video.",
                "areas": {"arts-creative": 4, "design-media": 4},
                "styles": {"creative": 5},
            },
            {
                "text": "Play football, run or train with friends.",
                "areas": {"sports-physical-education": 5},
                "styles": {"practical": 3},
            },
        ],
    },
    {
        "slug": "leaking-tap",
        "order": 3,
        "prompt": "A tap at home is leaking. What do you do?",
        "help_text": "",
        "options": [
            {
                "text": "Take it apart and try to fix it myself.",
                "areas": {"engineering-practical": 5},
                "styles": {"practical": 5},
            },
            {
                "text": "Look up how water systems work and why it leaks.",
                "areas": {"science-research": 4, "engineering-practical": 2},
                "styles": {"research": 4},
            },
            {
                "text": "Ask someone who knows and watch how they do it.",
                "areas": {"engineering-practical": 2, "education-teaching": 1},
                "styles": {"practical": 2, "people-focused": 2},
            },
            {
                "text": "Find a cheaper repair option and split the cost.",
                "areas": {"finance-accounting": 4, "business-entrepreneurship": 2},
                "styles": {"analytical": 3},
            },
        ],
    },
    {
        "slug": "science-lesson",
        "order": 4,
        "prompt": "In a science lesson, which part do you enjoy most?",
        "help_text": "",
        "options": [
            {
                "text": "Doing the experiment and recording what happens.",
                "areas": {"science-research": 5},
                "styles": {"research": 5, "practical": 3},
            },
            {
                "text": "Learning how the human body works.",
                "areas": {"medicine-healthcare": 5},
                "styles": {"research": 3},
            },
            {
                "text": "Checking the numbers and finding patterns.",
                "areas": {
                    "science-research": 2,
                    "finance-accounting": 3,
                    "technology-computing": 2,
                },
                "styles": {"analytical": 5},
            },
            {
                "text": "Explaining the idea to classmates who are stuck.",
                "areas": {"education-teaching": 5},
                "styles": {"communication": 4, "people-focused": 3},
            },
        ],
    },
    {
        "slug": "local-park",
        "order": 5,
        "prompt": "A local park is dirty and unsafe. What would you do first?",
        "help_text": "",
        "options": [
            {
                "text": "Draw a plan for a cleaner, safer space.",
                "areas": {"design-media": 3, "engineering-practical": 2},
                "styles": {"creative": 3, "practical": 2},
            },
            {
                "text": "Organise neighbours and ask the council to act.",
                "areas": {"government-public-admin": 5, "law-social-sciences": 2},
                "styles": {"communication": 4, "people-focused": 4},
            },
            {
                "text": "Study the soil, plants and animals to see the damage.",
                "areas": {"agriculture-environment": 5, "science-research": 2},
                "styles": {"research": 5},
            },
            {
                "text": "Write a post or story that makes people care.",
                "areas": {"journalism-communication": 5, "arts-creative": 2},
                "styles": {"creative": 4, "communication": 4},
            },
        ],
    },
    {
        "slug": "extra-lesson",
        "order": 6,
        "prompt": "Which school subject would you happily study for an extra hour?",
        "help_text": "",
        "options": [
            {
                "text": "Maths or physics.",
                "areas": {
                    "science-research": 3,
                    "engineering-practical": 2,
                    "finance-accounting": 2,
                },
                "styles": {"analytical": 5},
            },
            {
                "text": "Biology or chemistry.",
                "areas": {"science-research": 4, "medicine-healthcare": 4},
                "styles": {"research": 4},
            },
            {
                "text": "History, law or psychology.",
                "areas": {"law-social-sciences": 4, "government-public-admin": 2},
                "styles": {"research": 2, "analytical": 2},
            },
            {
                "text": "Art, design or music.",
                "areas": {"arts-creative": 5, "design-media": 3},
                "styles": {"creative": 5},
            },
        ],
    },
    {
        "slug": "school-trip",
        "order": 7,
        "prompt": "You are helping to plan a school trip. Which part do you enjoy most?",
        "help_text": "",
        "options": [
            {
                "text": "Compare prices and make the budget work.",
                "areas": {"finance-accounting": 5, "business-entrepreneurship": 2},
                "styles": {"analytical": 4},
            },
            {
                "text": "Choose a place people will love and plan fun activities.",
                "areas": {"hospitality-tourism": 5},
                "styles": {"people-focused": 4, "creative": 2},
            },
            {
                "text": "Check the rules, safety and permissions.",
                "areas": {"law-social-sciences": 3, "government-public-admin": 3},
                "styles": {"analytical": 3},
            },
            {
                "text": "Make the posters and the information pack.",
                "areas": {"design-media": 4, "journalism-communication": 2},
                "styles": {"creative": 4},
            },
        ],
    },
    {
        "slug": "which-problem",
        "order": 8,
        "prompt": "Which problem would you most like to help solve?",
        "help_text": "",
        "options": [
            {
                "text": "A disease that affects many people.",
                "areas": {"medicine-healthcare": 5},
                "styles": {"research": 4, "people-focused": 3},
            },
            {
                "text": "A machine that wastes energy.",
                "areas": {"engineering-practical": 5},
                "styles": {"practical": 4, "technical": 3},
            },
            {
                "text": "A community that feels ignored.",
                "areas": {
                    "government-public-admin": 3,
                    "education-teaching": 2,
                    "law-social-sciences": 2,
                },
                "styles": {"people-focused": 5, "communication": 3},
            },
            {
                "text": "A business that is losing customers.",
                "areas": {"business-entrepreneurship": 5, "finance-accounting": 2},
                "styles": {"analytical": 4},
            },
        ],
    },
    {
        "slug": "new-shop",
        "order": 9,
        "prompt": "A new shop opens in your area. What are you most curious about?",
        "help_text": "",
        "options": [
            {
                "text": "How they attract customers and make money.",
                "areas": {"business-entrepreneurship": 5, "finance-accounting": 2},
                "styles": {"analytical": 3},
            },
            {
                "text": "How the website and payment system work.",
                "areas": {"technology-computing": 5},
                "styles": {"technical": 4},
            },
            {
                "text": "How the space is decorated and designed.",
                "areas": {"design-media": 5},
                "styles": {"creative": 4},
            },
            {
                "text": "Where the products come from and how they are made.",
                "areas": {
                    "agriculture-environment": 3,
                    "engineering-practical": 2,
                    "business-entrepreneurship": 2,
                },
                "styles": {"research": 3},
            },
        ],
    },
    {
        "slug": "learn-to-do",
        "order": 10,
        "prompt": "Which of these would you most like to learn?",
        "help_text": "",
        "options": [
            {
                "text": "Take good photos and edit a short film.",
                "areas": {
                    "journalism-communication": 3,
                    "design-media": 4,
                    "arts-creative": 2,
                },
                "styles": {"creative": 4},
            },
            {
                "text": "Cook a full meal for ten people.",
                "areas": {"hospitality-tourism": 5},
                "styles": {"practical": 3},
            },
            {
                "text": "Repair a bike or a small engine.",
                "areas": {"engineering-practical": 5},
                "styles": {"practical": 5},
            },
            {
                "text": "Grow vegetables from seeds.",
                "areas": {"agriculture-environment": 5},
                "styles": {"practical": 3, "research": 2},
            },
        ],
    },
    {
        "slug": "group-role",
        "order": 11,
        "prompt": "In a group, which role do you usually take?",
        "help_text": "",
        "options": [
            {
                "text": "The planner who keeps track of time and tasks.",
                "areas": {"business-entrepreneurship": 3, "engineering-practical": 2},
                "styles": {"analytical": 3},
            },
            {
                "text": "The one who explains ideas and keeps people talking.",
                "areas": {"education-teaching": 3, "journalism-communication": 2},
                "styles": {"communication": 5, "people-focused": 3},
            },
            {
                "text": "The one who builds or tests the thing.",
                "areas": {"technology-computing": 3, "engineering-practical": 3},
                "styles": {"technical": 4, "practical": 3},
            },
            {
                "text": "The one who comes up with the unusual idea.",
                "areas": {"arts-creative": 4, "design-media": 3},
                "styles": {"creative": 5},
            },
        ],
    },
    {
        "slug": "town-project",
        "order": 12,
        "prompt": "A teacher asks for a project about your town. What do you make?",
        "help_text": "",
        "options": [
            {
                "text": "A survey with charts about what people think.",
                "areas": {
                    "science-research": 3,
                    "business-entrepreneurship": 2,
                    "finance-accounting": 2,
                },
                "styles": {"analytical": 4, "research": 3},
            },
            {
                "text": "A short documentary or podcast.",
                "areas": {"journalism-communication": 5},
                "styles": {"creative": 3, "communication": 4},
            },
            {
                "text": "A model or map of how to improve a building.",
                "areas": {"engineering-practical": 4, "design-media": 2},
                "styles": {"practical": 4},
            },
            {
                "text": "A guide to the best food and places to visit.",
                "areas": {"hospitality-tourism": 5},
                "styles": {"people-focused": 3, "creative": 2},
            },
        ],
    },
    {
        "slug": "news-story",
        "order": 13,
        "prompt": "Which news story would you read first?",
        "help_text": "",
        "options": [
            {
                "text": "A new treatment for a common illness.",
                "areas": {"medicine-healthcare": 5},
                "styles": {"research": 4},
            },
            {
                "text": "A court case about fairness and rights.",
                "areas": {"law-social-sciences": 5},
                "styles": {"analytical": 2},
            },
            {
                "text": "A new phone or AI tool.",
                "areas": {"technology-computing": 5},
                "styles": {"technical": 3},
            },
            {
                "text": "A big match or the results of a tournament.",
                "areas": {"sports-physical-education": 5},
                "styles": {"people-focused": 2},
            },
        ],
    },
    {
        "slug": "raise-money",
        "order": 14,
        "prompt": "You must raise money for a cause. What do you do?",
        "help_text": "",
        "options": [
            {
                "text": "Make a clear budget and track every rupee.",
                "areas": {"finance-accounting": 5},
                "styles": {"analytical": 4},
            },
            {
                "text": "Plan an event with food, music and guests.",
                "areas": {"hospitality-tourism": 4, "arts-creative": 2},
                "styles": {"people-focused": 4, "creative": 3},
            },
            {
                "text": "Design posters and run the social media page.",
                "areas": {"design-media": 4, "journalism-communication": 3},
                "styles": {"creative": 4},
            },
            {
                "text": "Write to local leaders and ask for support.",
                "areas": {"government-public-admin": 4, "law-social-sciences": 2},
                "styles": {"communication": 4},
            },
        ],
    },
    {
        "slug": "sounds-like-me",
        "order": 15,
        "prompt": "Which sentence sounds most like you?",
        "help_text": "",
        "options": [
            {
                "text": "I like to understand why things happen.",
                "areas": {"science-research": 4, "medicine-healthcare": 2},
                "styles": {"research": 5},
            },
            {
                "text": "I like to make things that look or feel good.",
                "areas": {"arts-creative": 4, "design-media": 4},
                "styles": {"creative": 5},
            },
            {
                "text": "I like to help people with their problems.",
                "areas": {"education-teaching": 3, "medicine-healthcare": 3},
                "styles": {"people-focused": 5},
            },
            {
                "text": "I like to win, improve and push my limits.",
                "areas": {"sports-physical-education": 5, "business-entrepreneurship": 2},
                "styles": {"practical": 3},
            },
        ],
    },
    {
        "slug": "one-week-company",
        "order": 16,
        "prompt": "A small company needs help for one week. Which task do you choose?",
        "help_text": "",
        "options": [
            {
                "text": "Sort out their accounts and find where money is lost.",
                "areas": {"finance-accounting": 5},
                "styles": {"analytical": 4},
            },
            {
                "text": "Build a simple website for them.",
                "areas": {"technology-computing": 5, "design-media": 2},
                "styles": {"technical": 4},
            },
            {
                "text": "Interview customers and write about what they need.",
                "areas": {"journalism-communication": 4, "business-entrepreneurship": 3},
                "styles": {"communication": 4, "research": 3},
            },
            {
                "text": "Organise their stock room and delivery schedule.",
                "areas": {"business-entrepreneurship": 3, "engineering-practical": 2},
                "styles": {"practical": 3, "analytical": 3},
            },
        ],
    },
    {
        "slug": "fun-book",
        "order": 17,
        "prompt": "What kind of book or video do you choose for fun?",
        "help_text": "",
        "options": [
            {
                "text": "How things are made, built or repaired.",
                "areas": {"engineering-practical": 5},
                "styles": {"practical": 4, "technical": 2},
            },
            {
                "text": "Nature, animals and the environment.",
                "areas": {"agriculture-environment": 4, "science-research": 2},
                "styles": {"research": 3},
            },
            {
                "text": "People's lives, feelings and why they act that way.",
                "areas": {
                    "law-social-sciences": 2,
                    "education-teaching": 2,
                    "medicine-healthcare": 2,
                },
                "styles": {"people-focused": 4, "research": 2},
            },
            {
                "text": "Fantasy worlds, art or music.",
                "areas": {"arts-creative": 5},
                "styles": {"creative": 5},
            },
        ],
    },
    {
        "slug": "ten-years",
        "order": 18,
        "prompt": "In ten years, which workplace sounds best?",
        "help_text": "",
        "options": [
            {
                "text": "A lab, hospital or research centre.",
                "areas": {"medicine-healthcare": 3, "science-research": 4},
                "styles": {"research": 4},
            },
            {
                "text": "An office where I plan, sell or manage projects.",
                "areas": {"business-entrepreneurship": 4, "finance-accounting": 2},
                "styles": {"analytical": 3, "communication": 2},
            },
            {
                "text": "A studio where I create and design.",
                "areas": {
                    "design-media": 4,
                    "arts-creative": 3,
                    "journalism-communication": 2,
                },
                "styles": {"creative": 5},
            },
            {
                "text": "Outside, on a site, a farm or on the move.",
                "areas": {
                    "agriculture-environment": 3,
                    "engineering-practical": 3,
                    "sports-physical-education": 2,
                    "hospitality-tourism": 2,
                },
                "styles": {"practical": 5},
            },
        ],
    },
]

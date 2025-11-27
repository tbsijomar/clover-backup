"""
Lark Interactive Card Builder
Provides utilities for building Lark interactive message cards
Reference: https://open.larksuite.com/document/ukTMukTMukTM/ugTNwUjL4UDM14CO1ATN
"""
import json
from typing import List, Dict, Any, Optional


class LarkCardBuilder:
    """
    Builder for Lark interactive message cards
    """

    def __init__(self):
        self.card = {
            "config": {
                "wide_screen_mode": True
            },
            "header": None,
            "elements": []
        }

    def set_header(self, title: str, template: str = "blue") -> "LarkCardBuilder":
        """
        Set card header

        Args:
            title: Header title text
            template: Color template (blue, turquoise, red, yellow, etc.)

        Returns:
            Self for chaining
        """
        self.card["header"] = {
            "template": template,
            "title": {
                "content": title,
                "tag": "plain_text"
            }
        }
        return self

    def add_markdown(self, content: str) -> "LarkCardBuilder":
        """
        Add markdown text element

        Args:
            content: Markdown content

        Returns:
            Self for chaining
        """
        self.card["elements"].append({
            "tag": "div",
            "text": {
                "content": content,
                "tag": "lark_md"
            }
        })
        return self

    def add_note(self, content: str) -> "LarkCardBuilder":
        """
        Add note text (smaller, gray text)

        Args:
            content: Note content

        Returns:
            Self for chaining
        """
        self.card["elements"].append({
            "tag": "note",
            "elements": [
                {
                    "tag": "plain_text",
                    "content": content
                }
            ]
        })
        return self

    def add_divider(self) -> "LarkCardBuilder":
        """
        Add a horizontal divider line

        Returns:
            Self for chaining
        """
        self.card["elements"].append({
            "tag": "hr"
        })
        return self

    def add_button(
        self,
        text: str,
        url: str,
        button_type: str = "primary"
    ) -> "LarkCardBuilder":
        """
        Add a single button

        Args:
            text: Button text
            url: Button URL
            button_type: Button type (primary, default, danger)

        Returns:
            Self for chaining
        """
        self.card["elements"].append({
            "tag": "action",
            "actions": [
                {
                    "tag": "button",
                    "text": {
                        "content": text,
                        "tag": "plain_text"
                    },
                    "url": url,
                    "type": button_type
                }
            ]
        })
        return self

    def add_button_group(self, buttons: List[Dict[str, str]]) -> "LarkCardBuilder":
        """
        Add a group of buttons

        Args:
            buttons: List of button dicts with keys: text, url, type (optional)

        Returns:
            Self for chaining

        Example:
            builder.add_button_group([
                {"text": "Authorize", "url": "http://...", "type": "primary"},
                {"text": "Learn More", "url": "http://...", "type": "default"}
            ])
        """
        actions = []
        for btn in buttons:
            actions.append({
                "tag": "button",
                "text": {
                    "content": btn["text"],
                    "tag": "plain_text"
                },
                "url": btn["url"],
                "type": btn.get("type", "default")
            })

        self.card["elements"].append({
            "tag": "action",
            "actions": actions
        })
        return self

    def add_field_group(self, fields: List[Dict[str, str]]) -> "LarkCardBuilder":
        """
        Add a group of field-value pairs

        Args:
            fields: List of field dicts with keys: name, value

        Returns:
            Self for chaining

        Example:
            builder.add_field_group([
                {"name": "Status", "value": "Active"},
                {"name": "Role", "value": "Developer"}
            ])
        """
        field_list = []
        for field in fields:
            field_list.append({
                "is_short": True,
                "text": {
                    "tag": "lark_md",
                    "content": f"**{field['name']}**\n{field['value']}"
                }
            })

        self.card["elements"].append({
            "tag": "div",
            "fields": field_list
        })
        return self

    def build(self) -> str:
        """
        Build the card and return as JSON string

        Returns:
            Card JSON string
        """
        return json.dumps(self.card, ensure_ascii=False)

    def build_dict(self) -> Dict[str, Any]:
        """
        Build the card and return as dict

        Returns:
            Card dict
        """
        return self.card


def build_authorization_card(auth_url: str) -> Dict[str, Any]:
    """
    Build authorization card for /start command

    Args:
        auth_url: OAuth authorization URL

    Returns:
        Card dict
    """
    card = LarkCardBuilder()
    card.set_header("Welcome to Project Clover!", "blue")
    card.add_markdown(
        "**Project Clover** is your AI-powered copilot for documentation, code search, issue tracking, and automated testing.\n\n"
        "Before I can assist you, please authorize this bot to access your Lark account."
    )
    card.add_divider()
    card.add_markdown(
        "**Important:** Please ensure you have access to the **HRS Task Monitoring** Lark Base and allow the bot to interact with it.\n\n"
        "This base contains Issue Logs for your handled projects (PeopleNavee or SAP). The bot will use it to:\n"
        "• Create and track tasks\n"
        "• Retrieve issue information\n"
        "• Update task status\n"
        "• Profile your work context"
    )
    card.add_divider()
    card.add_button("🔐 Authorize Now", auth_url, "primary")
    card.add_divider()
    card.add_button("🔐 Click Here to Authorize", auth_url, "primary")
    card.add_note("After authorization, I'll ask you a few questions to personalize your experience!")

    return card.build_dict()


def build_success_card(user_name: str) -> Dict[str, Any]:
    """
    Build authorization success card (simplified - no command section)

    Args:
        user_name: Authenticated user's name

    Returns:
        Card dict
    """
    card = LarkCardBuilder()
    card.set_header("Authorization Successful!", "green")
    card.add_markdown(
        f"**Welcome, {user_name}!** You're now authenticated and ready to use Project Clover.\n\n"
        "I'm here to help you with:\n\n"
        "• **Documentation queries** - Ask me about any topic\n"
        "• **Code search** - Find code snippets across repositories\n"
        "• **Test generation** - Create automated tests\n"
        "• **Issue tracking** - Get updates on your issues"
    )

    return card.build_dict()


def build_user_profiling_welcome_card() -> Dict[str, Any]:
    """
    Build the initial profiling welcome card

    Returns:
        Card dict
    """
    card = LarkCardBuilder()
    card.set_header("Welcome to Clover!", "turquoise")
    card.add_markdown(
        "👋 Hi there! I'm Clover, your intelligent work assistant.\n\n"
        "To help you better, I'd like to learn a bit about your work context. "
        "This will allow me to provide more relevant and personalized assistance.\n\n"
        "**Let's start with the basics - which company are you with?**\n"
        "_(e.g., Direc Business, Techignite, or another company)_"
    )
    return card.build_dict()


def build_error_card(error_message: str, title: str = "Error") -> Dict[str, Any]:
    """
    Build error card

    Args:
        error_message: Error message to display
        title: Card title

    Returns:
        Card dict
    """
    card = LarkCardBuilder()
    card.set_header(title, "red")
    card.add_markdown(error_message)

    return card.build_dict()


def build_profile_summary_card(profile_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build profile summary card for user confirmation

    Args:
        profile_data: Dictionary with company, role, solutions, clients

    Returns:
        Card dict
    """
    card = LarkCardBuilder()
    card.set_header("Profile Summary", "turquoise")
    card.add_markdown(
        "Great! Let me confirm the information I've collected about your work context:\n"
    )
    card.add_divider()
    
    # Build field list
    fields = []
    if profile_data.get("company"):
        fields.append({"name": "Company", "value": profile_data["company"]})
    if profile_data.get("role"):
        fields.append({"name": "Role", "value": profile_data["role"]})
    if profile_data.get("solutions"):
        solutions = ", ".join(profile_data["solutions"]) if isinstance(profile_data["solutions"], list) else profile_data["solutions"]
        fields.append({"name": "Solutions Supported", "value": solutions})
    if profile_data.get("clients"):
        clients = ", ".join(profile_data["clients"]) if isinstance(profile_data["clients"], list) else profile_data["clients"]
        fields.append({"name": "Handled Clients", "value": clients})
    
    card.add_field_group(fields)
    card.add_divider()
    card.add_markdown(
        "**Is this information correct?**\n\n"
        "Reply with **'Yes'** to confirm or **'No'** to restart the profiling."
    )
    
    return card.build_dict()


def build_ai_generated_profile_summary_card(summary: str, profile_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build AI-generated profile summary card for user confirmation

    This uses the summary generated by gpt-4o-mini to present the profile
    in a natural, conversational way.

    Args:
        summary: AI-generated summary text
        profile_data: Original profile data dict

    Returns:
        Card dict
    """
    card = LarkCardBuilder()
    card.set_header("Your Profile Summary", "turquoise")
    card.add_markdown(
        "Here's what I learned about you:\n\n" + summary
    )
    card.add_divider()
    card.add_markdown(
        "**Is this information correct?**\n\n"
        "Reply with **'Yes'** to confirm and start using Clover, or **'No'** to update your profile."
    )

    return card.build_dict()


def build_company_selection_card() -> Dict[str, Any]:
    """
    Build interactive card for company selection with TBSI/DBTI buttons

    Returns:
        Card dict with company selection buttons
    """
    return {
        "config": {
            "wide_screen_mode": True
        },
        "header": {
            "template": "turquoise",
            "title": {
                "content": "Welcome to Clover!",
                "tag": "plain_text"
            }
        },
        "elements": [
            {
                "tag": "div",
                "text": {
                    "content": "👋 Hi there! I'm Clover, your intelligent work assistant.\n\nTo help you better, I'd like to learn a bit about your work context.\n\n**Let's start with the basics - which company are you with?**",
                    "tag": "lark_md"
                }
            },
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {
                            "content": "TBSI",
                            "tag": "plain_text"
                        },
                        "type": "primary",
                        "value": {
                            "step": "company",
                            "selection": "Techignite Business Solutions Inc."
                        },
                        "action_type": "request"
                    },
                    {
                        "tag": "button",
                        "text": {
                            "content": "DBTI",
                            "tag": "plain_text"
                        },
                        "type": "primary",
                        "value": {
                            "step": "company",
                            "selection": "Direc Business Technologies Inc."
                        },
                        "action_type": "request"
                    }
                ]
            }
        ]
    }


def build_role_selection_card(company: str) -> Dict[str, Any]:
    """
    Build interactive card for role selection with predefined options and manual input

    Args:
        company: Selected company name

    Returns:
        Card dict with role selection form
    """
    return {
        "config": {
            "wide_screen_mode": True
        },
        "header": {
            "template": "turquoise",
            "title": {
                "content": "Role Selection",
                "tag": "plain_text"
            }
        },
        "elements": [
            {
                "tag": "div",
                "text": {
                    "content": f"Great! You're with **{company}**.\n\n**What's your role?**",
                    "tag": "lark_md"
                }
            },
            {
                "tag": "form",
                "name": "role_form",
                "elements": [
                    {
                        "tag": "select_static",
                        "name": "role_selection",
                        "placeholder": {
                            "tag": "plain_text",
                            "content": "Select your role or choose 'Other' to specify"
                        },
                        "options": [
                            {
                                "text": {
                                    "tag": "plain_text",
                                    "content": "R&D Technical Consultant"
                                },
                                "value": "R&D Technical Consultant"
                            },
                            {
                                "text": {
                                    "tag": "plain_text",
                                    "content": "Functional Consultant"
                                },
                                "value": "Functional Consultant"
                            },
                            {
                                "text": {
                                    "tag": "plain_text",
                                    "content": "HRS Technical Consultant"
                                },
                                "value": "HRS Technical Consultant"
                            },
                            {
                                "text": {
                                    "tag": "plain_text",
                                    "content": "Other (Specify below)"
                                },
                                "value": "other"
                            }
                        ],
                        "required": True
                    },
                    {
                        "tag": "input",
                        "name": "role_manual",
                        "placeholder": {
                            "tag": "plain_text",
                            "content": "If you selected 'Other', please specify your role here"
                        },
                        "required": False
                    },
                    {
                        "tag": "action",
                        "actions": [
                            {
                                "tag": "button",
                                "text": {
                                    "content": "Next",
                                    "tag": "plain_text"
                                },
                                "type": "primary",
                                "action_type": "form_submit",
                                "name": "role_submit"
                            }
                        ]
                    }
                ]
            }
        ]
    }


def build_solutions_selection_card(company: str, role: str) -> Dict[str, Any]:
    """
    Build interactive card for solutions selection

    Args:
        company: Selected company name
        role: Selected role

    Returns:
        Card dict with solutions selection buttons
    """
    return {
        "config": {
            "wide_screen_mode": True
        },
        "header": {
            "template": "turquoise",
            "title": {
                "content": "Solutions Supported",
                "tag": "plain_text"
            }
        },
        "elements": [
            {
                "tag": "div",
                "text": {
                    "content": f"Got it! You're a **{role}**.\n\n**Which Direc Business Technologies Solutions do you currently support?**\n_(You can select multiple solutions)_",
                    "tag": "lark_md"
                }
            },
            {
                "tag": "form",
                "name": "solutions_form",
                "elements": [
                    {
                        "tag": "multi_select_static",
                        "name": "solutions_selection",
                        "placeholder": {
                            "tag": "plain_text",
                            "content": "Select one or more solutions"
                        },
                        "options": [
                            {
                                "text": {
                                    "tag": "plain_text",
                                    "content": "SAP B1"
                                },
                                "value": "SAP B1"
                            },
                            {
                                "text": {
                                    "tag": "plain_text",
                                    "content": "People Navee Lotus"
                                },
                                "value": "People Navee Lotus"
                            },
                            {
                                "text": {
                                    "tag": "plain_text",
                                    "content": "People Navee V12"
                                },
                                "value": "People Navee V12"
                            },
                            {
                                "text": {
                                    "tag": "plain_text",
                                    "content": "People Navee V10"
                                },
                                "value": "People Navee V10"
                            }
                        ],
                        "required": True
                    },
                    {
                        "tag": "action",
                        "actions": [
                            {
                                "tag": "button",
                                "text": {
                                    "content": "Next",
                                    "tag": "plain_text"
                                },
                                "type": "primary",
                                "action_type": "form_submit",
                                "name": "solutions_submit"
                            }
                        ]
                    }
                ]
            }
        ]
    }


def build_client_handling_question_card(company: str, role: str, solutions: list) -> Dict[str, Any]:
    """
    Build interactive card asking if user handles specific clients

    Args:
        company: Selected company name
        role: Selected role
        solutions: List of selected solutions

    Returns:
        Card dict with Yes/No buttons
    """
    solutions_str = ", ".join(solutions) if isinstance(solutions, list) else solutions

    return {
        "config": {
            "wide_screen_mode": True
        },
        "header": {
            "template": "turquoise",
            "title": {
                "content": "Client Handling",
                "tag": "plain_text"
            }
        },
        "elements": [
            {
                "tag": "div",
                "text": {
                    "content": f"Excellent! You support: **{solutions_str}**.\n\n**Do you handle specific clients?**",
                    "tag": "lark_md"
                }
            },
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {
                            "content": "Yes",
                            "tag": "plain_text"
                        },
                        "type": "primary",
                        "value": {
                            "step": "client_handling",
                            "selection": "yes"
                        },
                        "action_type": "request"
                    },
                    {
                        "tag": "button",
                        "text": {
                            "content": "No (I'm a generalist)",
                            "tag": "plain_text"
                        },
                        "type": "default",
                        "value": {
                            "step": "client_handling",
                            "selection": "generalist"
                        },
                        "action_type": "request"
                    }
                ]
            }
        ]
    }


def build_client_list_input_card() -> Dict[str, Any]:
    """
    Build interactive card for manual client list input

    Returns:
        Card dict with text input for client list
    """
    return {
        "config": {
            "wide_screen_mode": True
        },
        "header": {
            "template": "turquoise",
            "title": {
                "content": "Client List",
                "tag": "plain_text"
            }
        },
        "elements": [
            {
                "tag": "div",
                "text": {
                    "content": "**Please list the clients you currently handle.**\n\n_(e.g., BSFIL, Mamasitas, Xentro, etc. - separate multiple with commas)_",
                    "tag": "lark_md"
                }
            },
            {
                "tag": "form",
                "name": "clients_form",
                "elements": [
                    {
                        "tag": "input",
                        "name": "clients_input",
                        "placeholder": {
                            "tag": "plain_text",
                            "content": "Enter client names separated by commas"
                        },
                        "required": True
                    },
                    {
                        "tag": "action",
                        "actions": [
                            {
                                "tag": "button",
                                "text": {
                                    "content": "Submit",
                                    "tag": "plain_text"
                                },
                                "type": "primary",
                                "action_type": "form_submit",
                                "name": "clients_submit"
                            }
                        ]
                    }
                ]
            }
        ]
    }


def build_profile_confirmation_card(summary: str) -> Dict[str, Any]:
    """
    Build profile confirmation card with Yes/No buttons

    Args:
        summary: AI-generated profile summary

    Returns:
        Card dict with confirmation buttons
    """
    return {
        "config": {
            "wide_screen_mode": True
        },
        "header": {
            "template": "turquoise",
            "title": {
                "content": "Your Profile Summary",
                "tag": "plain_text"
            }
        },
        "elements": [
            {
                "tag": "div",
                "text": {
                    "content": f"Here's what I learned about you:\n\n{summary}\n\n**Is this information correct?**",
                    "tag": "lark_md"
                }
            },
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {
                            "content": "Yes, looks good!",
                            "tag": "plain_text"
                        },
                        "type": "primary",
                        "value": {
                            "step": "confirmation",
                            "selection": "yes"
                        },
                        "action_type": "request"
                    },
                    {
                        "tag": "button",
                        "text": {
                            "content": "No, restart profiling",
                            "tag": "plain_text"
                        },
                        "type": "danger",
                        "value": {
                            "step": "confirmation",
                            "selection": "no"
                        },
                        "action_type": "request"
                    }
                ]
            }
        ]
    }


def build_profile_complete_card() -> Dict[str, Any]:
    """
    Build profile completion message card

    Returns:
        Card dict for profile completion
    """
    return {
        "config": {
            "wide_screen_mode": True
        },
        "header": {
            "template": "green",
            "title": {
                "content": "Profile Complete!",
                "tag": "plain_text"
            }
        },
        "elements": [
            {
                "tag": "div",
                "text": {
                    "content": "**Thank you!** Your profile has been saved.\n\nI now have a better understanding of your work context and can provide more relevant assistance.",
                    "tag": "lark_md"
                }
            },
            {
                "tag": "hr"
            },
            {
                "tag": "div",
                "text": {
                    "content": "**What would you like to do next?**\n\n• Ask me questions about your documentation\n• Search for code snippets\n• Track issues in your projects\n• Manage Lark Base records\n\nJust ask me anything to get started!",
                    "tag": "lark_md"
                }
            }
        ]
    }

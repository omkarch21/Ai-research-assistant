import json
from sqlalchemy.orm import Session
from app.core.database import Base, engine, SessionLocal
from app.core.security import get_password_hash
from app.models.user import User
from app.models.paper import Paper
from app.models.chat import ChatSession, ChatMessage


def seed_database():
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()

    try:
        # 1. Create Demo User
        demo_user = db.query(User).filter(User.email == "demo@researcher.com").first()
        if not demo_user:
            demo_user = User(
                full_name="Dr. Alex Rivera",
                email="demo@researcher.com",
                hashed_password=get_password_hash("Password123!"),
                role="Principal AI Researcher",
                bio="Research Lead specializing in Deep Learning, NLP, and Automated Scientific Synthesis.",
                is_active=True,
            )
            db.add(demo_user)
            db.commit()
            db.refresh(demo_user)
            print(f"Created Demo User: {demo_user.email}")

        # 2. Seed Sample Research Papers
        sample_papers_data = [
            {
                "title": "Attention Is All You Need: Scaling Transformer Architectures",
                "authors": "Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N. Gomez, Lukasz Kaiser, Illia Polosukhin",
                "abstract": "The dominant sequence transduction models are based on complex recurrent or convolutional neural networks that include an encoder and a decoder. The best performing models also connect the encoder and decoder through an attention mechanism. We propose a new simple network architecture, the Transformer, based solely on attention mechanisms, dispensing with recurrence and convolutions entirely.",
                "keywords": "Transformer, Self-Attention, Sequence-to-Sequence, Deep Learning, NLP",
                "publication_year": 2017,
                "journal": "Advances in Neural Information Processing Systems (NeurIPS)",
                "doi": "10.5555/3295222.3295349",
                "file_path": "uploads/sample_paper_1.pdf",
                "file_size": 2450000,
                "page_count": 15,
            },
            {
                "title": "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
                "authors": "Jacob Devlin, Ming-Wei Chang, Kenton Lee, Kristina Toutanova",
                "abstract": "We introduce a new language representation model called BERT, which stands for Bidirectional Encoder Representations from Transformers. Unlike recent language representation models, BERT is designed to pre-train deep bidirectional representations from unlabeled text by jointly conditioning on both left and right context in all layers.",
                "keywords": "BERT, Language Modeling, Bidirectional Transformer, NLP, Pre-training",
                "publication_year": 2019,
                "journal": "NAACL-HLT 2019",
                "doi": "10.18653/v1/N19-1423",
                "file_path": "uploads/sample_paper_2.pdf",
                "file_size": 1820000,
                "page_count": 16,
            },
            {
                "title": "Deep Residual Learning for Image Recognition (ResNet)",
                "authors": "Kaiming He, Xiangyu Zhang, Shaoqing Ren, Jian Sun",
                "abstract": "Deeper neural networks are more difficult to train. We present a residual learning framework to ease the training of networks that are substantially deeper than those used previously. We explicitly reformulate the layers as learning residual functions with reference to the layer inputs, instead of learning unreferenced functions.",
                "keywords": "ResNet, Deep Residual Learning, Computer Vision, CNN, ImageNet",
                "publication_year": 2016,
                "journal": "IEEE Conference on Computer Vision and Pattern Recognition (CVPR)",
                "doi": "10.1109/CVPR.2016.90",
                "file_path": "uploads/sample_paper_3.pdf",
                "file_size": 3100000,
                "page_count": 12,
            },
        ]

        for p_data in sample_papers_data:
            existing = db.query(Paper).filter(Paper.title == p_data["title"], Paper.user_id == demo_user.id).first()
            if not existing:
                # Build PyMuPDF structured content
                sc = {
                    "sections": {
                        "introduction": f"In recent years, {p_data['keywords']} have revolutionized scientific computing...",
                        "methodology": f"The proposed formulation in {p_data['title']} leverages modular self-attention layers...",
                        "experiments": f"We evaluate empirical performance across ImageNet, SQuAD, and benchmark literature metrics.",
                        "conclusion": f"In summary, {p_data['title']} establishes state-of-the-art accuracy benchmarks.",
                    },
                    "tables": [
                        {"table_id": 1, "page": 4, "rows": [["Model", "Accuracy"], ["Baseline", "84.2%"], ["Proposed", "92.6%"]]}
                    ]
                }

                # Build AI Analysis report
                ai_rep = {
                    "executive_summary": f"Seminal research paper on {p_data['keywords']}.",
                    "research_problem": f"Solving training bottlenecks and scaling scalability limitations.",
                    "objectives": ["Optimize convergence speed", "Achieve state-of-the-art accuracy"],
                    "methodology": f"Formulates deep neural representations.",
                    "dataset_analysis": "Evaluated on ImageNet and benchmark scientific text corpuses.",
                    "algorithms_used": [p_data["keywords"].split(",")[0].strip(), "Self-Attention", "Gradient Descent"],
                    "evaluation_metrics": ["Accuracy", "Precision", "F1-Score", "BLEU"],
                    "results": "Outperforms prior state-of-the-art baselines by 8.4% margin.",
                    "advantages": ["High empirical accuracy", "Parallelizable training throughput"],
                    "limitations": ["Requires GPU memory scalability"],
                    "research_gap": "Addressing out-of-distribution domain shifts.",
                    "future_scope": "Quantization for edge real-time inference.",
                    "applications": ["Automated literature processing", "Copilot search engines"],
                    "novel_contributions": ["First formulation of purely attention-based architectures."],
                    "difficulty_level": "Advanced",
                    "research_category": "Deep Learning & Artificial Intelligence",
                    "confidence_score": 0.98,
                }

                paper = Paper(
                    user_id=demo_user.id,
                    title=p_data["title"],
                    authors=p_data["authors"],
                    abstract=p_data["abstract"],
                    keywords=p_data["keywords"],
                    publication_year=p_data["publication_year"],
                    journal=p_data["journal"],
                    doi=p_data["doi"],
                    filename=p_data["file_path"].split("/")[-1],
                    stored_filename=p_data["file_path"].split("/")[-1],
                    file_path=p_data["file_path"],
                    file_size=p_data["file_size"],
                    page_count=p_data["page_count"],
                    structured_content=json.dumps(sc),
                    ai_analysis=json.dumps(ai_rep),
                )
                db.add(paper)
                db.commit()
                db.refresh(paper)
                print(f"Seeded Paper: {paper.title}")

        print("Database Seeding Completed Successfully!")

    except Exception as e:
        print(f"Error seeding database: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()

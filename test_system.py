"""
Test script to verify the RAG system is working correctly
Run this before your demo to make sure everything is set up properly
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_environment():
    """Test 1: Check environment variables"""
    print("🔍 Test 1: Environment Variables")
    print("-" * 50)
    
    groq_key = os.getenv("GROQ_API_KEY")
    if groq_key and groq_key != "your_groq_api_key_here":
        print("✅ GROQ_API_KEY is set")
        print(f"   Key starts with: {groq_key[:10]}...")
    else:
        print("❌ GROQ_API_KEY not set or is placeholder")
        return False
    
    print()
    return True


def test_imports():
    """Test 2: Check if all required packages are installed"""
    print("🔍 Test 2: Package Imports")
    print("-" * 50)
    
    required_packages = [
        ('langchain', 'LangChain'),
        ('langchain_groq', 'LangChain Groq'),
        ('chromadb', 'ChromaDB'),
        ('sentence_transformers', 'Sentence Transformers'),
        ('gradio', 'Gradio'),
        ('pandas', 'Pandas'),
        ('requests', 'Requests'),
        ('tqdm', 'TQDM'),
    ]
    
    all_good = True
    for package, name in required_packages:
        try:
            __import__(package)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} - Not installed")
            all_good = False
    
    print()
    return all_good


def test_groq_connection():
    """Test 3: Test Groq API connection"""
    print("🔍 Test 3: Groq API Connection")
    print("-" * 50)
    
    try:
        from langchain_groq import ChatGroq
        
        groq_key = os.getenv("GROQ_API_KEY")
        llm = ChatGroq(
            temperature=0,
            model_name="llama-3.1-70b-versatile",
            groq_api_key=groq_key
        )
        
        # Test with a simple query
        response = llm.invoke("Say 'Hello' in one word")
        print("✅ Groq API is working")
        print(f"   Test response: {response.content}")
        
    except Exception as e:
        print(f"❌ Groq API connection failed: {e}")
        return False
    
    print()
    return True


def test_embeddings():
    """Test 4: Test embedding model"""
    print("🔍 Test 4: Embedding Model")
    print("-" * 50)
    
    try:
        from langchain_community.embeddings import HuggingFaceEmbeddings
        
        print("   Loading embedding model (may take a minute first time)...")
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'}
        )
        
        # Test embedding
        test_text = "This is a test"
        embedding = embeddings.embed_query(test_text)
        
        print(f"✅ Embedding model loaded")
        print(f"   Embedding dimension: {len(embedding)}")
        
    except Exception as e:
        print(f"❌ Embedding model failed: {e}")
        return False
    
    print()
    return True


def test_vectorstore():
    """Test 5: Test vector store creation"""
    print("🔍 Test 5: Vector Store")
    print("-" * 50)
    
    try:
        from langchain_community.vectorstores import Chroma
        from langchain_community.embeddings import HuggingFaceEmbeddings
        from langchain.schema import Document
        
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'}
        )
        
        # Create a small test vector store
        test_docs = [
            Document(page_content="Beti Bachao Beti Padhao is for girl child education"),
            Document(page_content="National Scholarship Portal for students")
        ]
        
        vectorstore = Chroma.from_documents(
            documents=test_docs,
            embedding=embeddings,
            persist_directory="./test_chroma_db"
        )
        
        # Test retrieval
        results = vectorstore.similarity_search("girl education", k=1)
        
        print(f"✅ Vector store working")
        print(f"   Test search found: {len(results)} documents")
        
        # Cleanup
        import shutil
        if os.path.exists("./test_chroma_db"):
            shutil.rmtree("./test_chroma_db")
        
    except Exception as e:
        print(f"❌ Vector store failed: {e}")
        return False
    
    print()
    return True


def test_full_pipeline():
    """Test 6: Test complete RAG pipeline"""
    print("🔍 Test 6: Complete RAG Pipeline")
    print("-" * 50)
    
    try:
        from langchain_groq import ChatGroq
        from langchain_community.vectorstores import Chroma
        from langchain_community.embeddings import HuggingFaceEmbeddings
        from langchain.chains import RetrievalQA
        from langchain.schema import Document
        
        # Initialize components
        groq_key = os.getenv("GROQ_API_KEY")
        
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'}
        )
        
        llm = ChatGroq(
            temperature=0.3,
            model_name="llama-3.1-70b-versatile",
            groq_api_key=groq_key
        )
        
        # Create test vector store
        test_docs = [
            Document(page_content="""
Scheme: Beti Bachao Beti Padhao
Eligibility: Girl child studying from class 1 to 12
Benefits: Financial assistance for education
State: National
            """),
            Document(page_content="""
Scheme: National Scholarship Portal
Eligibility: Students from class 9 to post-graduation
Benefits: Scholarship ranging from 3000 to 20000 per year
State: National
            """)
        ]
        
        vectorstore = Chroma.from_documents(
            documents=test_docs,
            embedding=embeddings,
            persist_directory="./test_chroma_db"
        )
        
        # Create QA chain
        qa_chain = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=vectorstore.as_retriever(search_kwargs={"k": 2}),
            return_source_documents=True
        )
        
        # Test query
        result = qa_chain.invoke({"query": "What schemes are available for girl students in class 9?"})
        
        print("✅ Complete RAG pipeline working")
        print(f"   Test query processed successfully")
        print(f"   Response length: {len(result['result'])} characters")
        
        # Cleanup
        import shutil
        if os.path.exists("./test_chroma_db"):
            shutil.rmtree("./test_chroma_db")
        
    except Exception as e:
        print(f"❌ RAG pipeline failed: {e}")
        return False
    
    print()
    return True


def run_all_tests():
    """Run all tests"""
    print("="*50)
    print("🚀 GOVERNMENT SCHEMES RAG - SYSTEM TEST")
    print("="*50)
    print()
    
    tests = [
        ("Environment Setup", test_environment),
        ("Package Imports", test_imports),
        ("Groq API", test_groq_connection),
        ("Embedding Model", test_embeddings),
        ("Vector Store", test_vectorstore),
        ("RAG Pipeline", test_full_pipeline),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}\n")
            results.append((test_name, False))
    
    # Summary
    print("="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{status} - {test_name}")
    
    print()
    print(f"Score: {passed}/{total} tests passed")
    
    if passed == total:
        print()
        print("🎉 All tests passed! Your system is ready!")
        print()
        print("Next steps:")
        print("1. Run: python app.py")
        print("2. Open the Gradio interface in your browser")
        print("3. Test with sample questions")
        print("4. You're ready for your hackathon demo!")
    else:
        print()
        print("⚠️  Some tests failed. Please fix the issues above.")
        print()
        print("Common fixes:")
        print("- Install missing packages: pip install -r requirements.txt")
        print("- Check GROQ_API_KEY in .env file")
        print("- Ensure you have internet connection for API calls")
    
    print("="*50)


if __name__ == "__main__":
    run_all_tests()
